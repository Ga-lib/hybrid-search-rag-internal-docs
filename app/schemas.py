from pydantic import BaseModel, ConfigDict, Field

class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=10)

class Source(BaseModel):
    citation_id: str
    source_id: str
    filename: str
    chunk_id: int
    text: str
    rerank_score: float | None = None

class AnswerSegment(BaseModel):
    text: str
    citations: list[str] = Field(default_factory=list)

class QueryResponse(BaseModel):
    answer: str
    segments: list[AnswerSegment]
    sources: list[Source]
    verified: bool
    retrieval: dict[str, int]
