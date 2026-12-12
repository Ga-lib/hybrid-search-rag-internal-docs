import json
import re
from pathlib import Path
from threading import RLock
from typing import Any
from rank_bm25 import BM25Okapi

_TOKEN_RE = re.compile(r"(?u)\\b\\w+\\b")

def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())

def reciprocal_rank_fusion(ranked_lists: list[list[dict[str, Any]]], k: int = 60) -> list[dict[str, Any]]:
    scores, docs = {}, {}
    for ranked in ranked_lists:
        seen = set()
        for rank, item in enumerate(ranked, start=1):
            key = str(item["id"])
            if key in seen:
                continue
            seen.add(key)
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank)
            docs[key] = item
    return [{**docs[key], "rrf_score": score} for key, score in
            sorted(scores.items(), key=lambda pair: pair[1], reverse=True)]

class BM25Store:
    """JSON-backed BM25 corpus; rebuilds the index on load without unsafe pickle."""
    def __init__(self, path: str):
        self.path = Path(path)
        self.lock = RLock()
        self.records: dict[str, dict[str, Any]] = {}
        self.index = None
        self._ordered = []
        self._tokenized = []
        self._load()

    def _load(self):
        if self.path.exists():
            self.records = {x["id"]: x for x in json.loads(self.path.read_text(encoding="utf-8"))}
        self._rebuild()

    def _rebuild(self):
        self._ordered = list(self.records.values())
        self._tokenized = [tokenize(x["text"]) for x in self._ordered]
        self.index = BM25Okapi(self._tokenized) if self._ordered else None

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(json.dumps(list(self.records.values()), ensure_ascii=False), encoding="utf-8")
        temp.replace(self.path)

    def upsert(self, items):
        with self.lock:
            for item in items:
                self.records[str(item["id"])] = item
            self._rebuild()
            self._save()

    def delete_source(self, source_id: str):
        with self.lock:
            self.records = {k:v for k,v in self.records.items()
                            if v["metadata"]["source_id"] != source_id}
            self._rebuild()
            self._save()

    def search(self, query: str, top_k: int):
        with self.lock:
            query_tokens = set(tokenize(query))
            if self.index is None or not query_tokens:
                return []
            scores = self.index.get_scores(list(query_tokens))
            # BM25Okapi can assign zero IDF to terms found in half of a tiny corpus.
            # Keep lexical-overlap matches even when their valid BM25 score is zero.
            matches = [i for i, tokens in enumerate(self._tokenized)
                       if query_tokens.intersection(tokens)]
            indices = sorted(matches, key=lambda i: scores[i], reverse=True)
            return [{**self._ordered[i], "bm25_score": float(scores[i])}
                    for i in indices[:top_k]]
