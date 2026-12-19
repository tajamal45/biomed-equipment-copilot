"""Grounded RAG: verify model -> retrieve exact-model chunks -> generate -> cite."""
from __future__ import annotations
from dataclasses import dataclass, field
from ai.prompts import SAFETY_KEYWORDS, SYSTEM_PROMPT
from ai.provider_interface import AIProvider, ProviderError
from ai.retrieval import Retrieved, confidence, manuals_for_model, retrieve
from core.config import INSUFFICIENT


@dataclass
class Answer:
    text: str
    sources: list[Retrieved] = field(default_factory=list)
    confidence: str = "None"
    provider_used: str = "None (retrieval only)"
    safety_warning: str = ""
    error: str = ""


def _safety_warning(question: str) -> str:
    q = question.lower()
    if any(k in q for k in SAFETY_KEYWORDS):
        return ("Safety-critical topic: this retrieves documentation only. Follow the "
                "manufacturer procedure and hospital policy, with authorized personnel. "
                "This tool does not authorize repair, calibration, or modification.")
    return ""


def answer_question(session, question: str, manufacturer: str, model_number: str,
                    provider: AIProvider | None, consent_to_send: bool = False) -> Answer:
    warn = _safety_warning(question)
    if not manufacturer or not model_number:
        return Answer("Select the exact equipment (manufacturer and model) first, so "
                      "documentation from other models is never mixed in.",
                      safety_warning=warn)
    if not manuals_for_model(session, manufacturer, model_number):
        return Answer(f"No current manual is indexed for {manufacturer} {model_number}. "
                      f"{INSUFFICIENT} Upload the manufacturer manual for this exact model "
                      "in Manual Library.", safety_warning=warn)
    results = retrieve(session, question, manufacturer, model_number)
    if not results:
        return Answer(INSUFFICIENT, confidence=confidence(results), safety_warning=warn)

    excerpts = "\n\n".join(
        f"--- Source {i+1}: {r.manual.title} (rev. {r.manual.revision or 'n/a'}), "
        f"page {r.chunk.page_number}, section: {r.chunk.section_heading or 'n/a'} ---\n"
        f"{r.chunk.chunk_text}" for i, r in enumerate(results))

    if provider is None or not provider.configured or not consent_to_send:
        # Extractive fallback: show the documented excerpts themselves, no AI claims.
        reason = ("No API key added yet — add your own in Settings (BYOK)" if provider is None or not provider.configured
                  else "External AI sending not authorized for this question")
        body = "\n\n".join(f"**{r.citation}**\n\n> {r.chunk.chunk_text[:900]}" for r in results[:4])
        return Answer(f"{reason}, so here are the matching manufacturer excerpts verbatim "
                      f"for {manufacturer} {model_number}. Verify them in the manual before acting.\n\n{body}",
                      sources=results, confidence=confidence(results),
                      provider_used="None (retrieval only)", safety_warning=warn)
    prompt = (f"Equipment: {manufacturer} {model_number} (exact model — do not use other models)\n\n"
              f"Manufacturer documentation excerpts:\n{excerpts}\n\nQuestion: {question}\n\n"
              "Answer with: 1) Direct answer, 2) Relevant manufacturer documentation, "
              "with [Document title, p. PAGE] citations for every factual claim.")
    try:
        text = provider.generate(SYSTEM_PROMPT, prompt)
    except ProviderError as e:
        return Answer("", sources=results, confidence=confidence(results),
                      provider_used=provider.name, safety_warning=warn, error=str(e))
    return Answer(text or INSUFFICIENT, sources=results, confidence=confidence(results),
                  provider_used=f"{provider.name} ({provider.model})", safety_warning=warn)
