from __future__ import annotations
import math, re, uuid
from collections import Counter
from pathlib import Path
from typing import Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import Settings
from app.retrieval import BM25Store, reciprocal_rank_fusion, tokenize
from app.schemas import AnswerSegment, Source
from app.verification import render_answer, validate_citations

class DemoRAGService:
    """Offline persistent hybrid-search demo; local TF-IDF, BM25, RRF and extractive citations."""
    def __init__(self, settings: Settings):
        self.settings = settings
        self.bm25 = BM25Store(settings.bm25_store_path)
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap, add_start_index=True)
        if settings.demo_seed_samples and not self.bm25.records:
            sample_dir = Path(__file__).resolve().parent.parent / "sample_docs"
            for path in sorted(sample_dir.glob("*.md")):
                self.ingest(path.name, path.read_text(encoding="utf-8"))

    def ingest(self, filename: str, text: str) -> dict[str, Any]:
        source_id = str(uuid.uuid4())
        docs = self.splitter.create_documents([text], metadatas=[{"source_id": source_id, "filename": filename}])
        chunks = []
        for number, doc in enumerate(docs):
            chunks.append({"id": f"{source_id}:{number}", "text": doc.page_content, "metadata": {
                **doc.metadata, "source_id": source_id, "filename": filename, "chunk_id": number,
                "start_index": int(doc.metadata.get("start_index", 0))}})
        self.bm25.upsert(chunks)
        return {"source_id": source_id, "filename": filename, "chunks": len(chunks), "mode": "demo"}

    def list_documents(self) -> list[dict[str, Any]]:
        found: dict[str, dict[str, Any]] = {}
        for item in self.bm25.records.values():
            meta = item["metadata"]
            doc = found.setdefault(meta["source_id"], {"source_id": meta["source_id"], "filename": meta["filename"], "chunks": 0})
            doc["chunks"] += 1
        return sorted(found.values(), key=lambda x: x["filename"].lower())

    def delete_document(self, source_id: str) -> None:
        self.bm25.delete_source(source_id)

    def _dense_search(self, question: str, top_k: int) -> list[dict[str, Any]]:
        records = list(self.bm25.records.values())
        if not records: return []
        tokenized = [tokenize(item["text"]) for item in records]
        df: Counter[str] = Counter()
        for tokens in tokenized: df.update(set(tokens))
        n = len(records)
        qterms = set(tokenize(question))
        if not qterms: return []
        qweights = {t: math.log((n + 1) / (df.get(t, 0) + 1)) + 1 for t in qterms}
        qnorm = math.sqrt(sum(v*v for v in qweights.values()))
        ranked = []
        for item, tokens in zip(records, tokenized, strict=True):
            tf = Counter(tokens)
            weights = {t: (1 + math.log(freq)) * (math.log((n + 1) / (df[t] + 1)) + 1)
                       for t, freq in tf.items() if t in qterms}
            dot = sum(weights.get(t, 0.0) * qweights[t] for t in qterms)
            norm = math.sqrt(sum(v*v for v in weights.values()))
            score = dot / (norm * qnorm) if norm and qnorm else 0.0
            if score > 0: ranked.append({**item, "dense_score": score})
        ranked.sort(key=lambda x: x["dense_score"], reverse=True)
        return ranked[:top_k]

    @staticmethod
    def _extractive_segments(question: str, selected: list[dict[str, Any]]) -> list[dict[str, Any]]:
        terms = set(tokenize(question)); candidates = []
        for index, item in enumerate(selected, start=1):
            for sentence in re.split(r"(?<=[.!?])\\s+|\\n+", item["text"]):
                sentence = sentence.strip(" \\t\\r\\n-•")
                overlap = len(terms.intersection(tokenize(sentence)))
                if len(sentence) >= 24 and overlap:
                    candidates.append((overlap / max(1, len(terms)), sentence, f"S{index}"))
        candidates.sort(key=lambda x: x[0], reverse=True)
        output=[]; seen=set()
        for _, sentence, citation in candidates:
            if sentence.casefold() in seen: continue
            seen.add(sentence.casefold()); output.append({"text": sentence, "citations": [citation]})
            if len(output) == 4: break
        return output

    def query(self, question: str, top_k: int) -> dict[str, Any]:
        dense = self._dense_search(question, self.settings.dense_top_k)
        sparse = self.bm25.search(question, self.settings.bm25_top_k)
        fused = reciprocal_rank_fusion([dense, sparse], k=self.settings.rrf_k)
        if not fused:
            return {"answer": "I could not find matching information in the indexed documents.", "segments": [],
                    "sources": [], "verified": True, "retrieval": {"dense":len(dense),"bm25":len(sparse),"fused":0,"reranked":0}, "mode":"demo"}
        terms=set(tokenize(question)); candidates=fused[:max(self.settings.rerank_top_k*3,top_k)]
        ranked=[]
        for item in candidates:
            overlap=len(terms.intersection(tokenize(item["text"])))/max(1,len(terms))
            ranked.append({**item,"rerank_score":0.7*overlap+0.3*float(item.get("dense_score",0.0))})
        ranked.sort(key=lambda x:x["rerank_score"],reverse=True)
        selected=ranked[:min(max(top_k,1),self.settings.rerank_top_k)]
        sources=[]
        for i,item in enumerate(selected,1):
            meta=item["metadata"]
            sources.append(Source(citation_id=f"S{i}",source_id=meta["source_id"],filename=meta["filename"],
                chunk_id=int(meta["chunk_id"]),text=item["text"],rerank_score=float(item["rerank_score"])))
        valid=validate_citations(self._extractive_segments(question,selected),{s.citation_id for s in sources})
        evidence={s.citation_id:s.text for s in sources}
        verified=[seg for seg in valid if any(seg["text"] in evidence[c] for c in seg["citations"])]
        segments=[AnswerSegment(**seg) for seg in verified]
        answer=render_answer(verified) if verified else "I found related passages, but no complete sentence could be safely extracted. Try a more specific question."
        return {"answer":answer,"segments":segments,"sources":sources,"verified":len(verified)==len(valid),
                "retrieval":{"dense":len(dense),"bm25":len(sparse),"fused":len(fused),"reranked":len(selected)},"mode":"demo"}
