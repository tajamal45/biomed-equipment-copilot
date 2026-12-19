"""Model-exact retrieval: chunks are filtered to one manufacturer + model BEFORE ranking."""
from __future__ import annotations
from dataclasses import dataclass
from core.security import normalize_model
from database.models import Manual, ManualChunk
from document_processing.embeddings import BM25Index, dense_rank, tokenize


@dataclass
class Retrieved:
    chunk: ManualChunk
    manual: Manual
    score: float

    @property
    def citation(self) -> str:
        rev = f", rev. {self.manual.revision}" if self.manual.revision else ""
        head = f", § {self.chunk.section_heading}" if self.chunk.section_heading else ""
        return f"[{self.manual.title}{rev}, p. {self.chunk.page_number}{head}]"


def manuals_for_model(session, manufacturer: str, model_number: str) -> list[Manual]:
    mfr, mdl = normalize_model(manufacturer), normalize_model(model_number)
    return [m for m in session.query(Manual).filter_by(is_current=True).all()
            if normalize_model(m.manufacturer) == mfr and normalize_model(m.model_number) == mdl]


def retrieve(session, query: str, manufacturer: str, model_number: str,
             top_k: int = 6) -> list[Retrieved]:
    manuals = manuals_for_model(session, manufacturer, model_number)
    if not manuals:
        return []
    by_id = {m.id: m for m in manuals}
    chunks = (session.query(ManualChunk)
              .filter(ManualChunk.manual_id.in_(list(by_id))).all())
    if not chunks:
        return []
    texts = [f"{c.section_heading} {c.chunk_text}" for c in chunks]
    scores = dense_rank(query, texts)
    if scores is None:
        scores = BM25Index(texts).scores(query)
    # Require real term overlap so unrelated questions return nothing (no fabrication).
    q_terms = set(tokenize(query))
    ranked = []
    for chunk, score, text in zip(chunks, scores, texts):
        overlap = q_terms & set(tokenize(text))
        if score > 0 and overlap:
            ranked.append(Retrieved(chunk, by_id[chunk.manual_id], float(score)))
    ranked.sort(key=lambda r: r.score, reverse=True)
    return ranked[:top_k]


def confidence(results: list[Retrieved]) -> str:
    if not results:
        return "None — no matching documentation"
    top = results[0].score
    if top >= 4:
        return "High (strong retrieval match)"
    if top >= 1.5:
        return "Medium (partial retrieval match — verify pages)"
    return "Low (weak retrieval match — verify pages carefully)"
