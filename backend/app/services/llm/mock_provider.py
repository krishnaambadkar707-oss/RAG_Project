import re
from typing import List, Optional
from app.services.llm.base import LLMProvider, LLMResponse

STOP_WORDS = {
    "what", "is", "are", "was", "were", "the", "how", "do", "does", "did",
    "to", "a", "an", "of", "and", "or", "in", "for", "on", "with", "by",
    "from", "at", "as", "can", "could", "should", "would", "will", "you",
    "tell", "me", "about", "this", "that", "these", "those", "there", "their",
    "it", "its", "be", "have", "has", "had", "when", "where", "which", "who",
    "why", "explain", "describe", "give", "show", "exact", "specific"
}

class MockLLMProvider(LLMProvider):
    """
    Extractive grounded LLM simulation engine for local zero-cost execution, testing,
    and reliable offline demos. Grounds every statement and enforces strict abstention.
    """
    def __init__(self, model_name: str = "atlas-grounded-synthesizer-v1"):
        self._model = model_name

    @property
    def model_name(self) -> str:
        return self._model

    def generate_grounded_answer(
        self,
        question: str,
        retrieved_contexts: List[dict],
        conversation_history: Optional[List[dict]] = None
    ) -> LLMResponse:
        if not retrieved_contexts:
            return LLMResponse(
                text="I couldn't find enough evidence in the selected documents to answer confidently.",
                cited_indices=[],
                is_abstention=True,
                model_name=self._model
            )

        q_words = set(re.findall(r"[a-z0-9#]+", question.lower()))
        q_keywords = {w for w in q_words if w not in STOP_WORDS and len(w) > 1}
        if not q_keywords:
            q_keywords = q_words

        # Require meaningful overlap to avoid citing unrelated chunks
        min_overlap = 1 if len(q_keywords) <= 2 else 2

        scored_snippets = []
        for idx, item in enumerate(retrieved_contexts):
            text = item.get("text", "")
            # Split cleanly on sentence endings and line breaks so bullet items stay crisp
            segments = re.split(r"(?<=[.!?])\s+|\n+", text)
            matching_sentences = []

            for seg in segments:
                clean_seg = seg.strip().lstrip("-*• ").strip()
                if len(clean_seg) < 8:
                    continue
                seg_words = set(re.findall(r"[a-z0-9#]+", clean_seg.lower()))
                overlap = seg_words & q_keywords
                if overlap:
                    score = len(overlap) / max(1, len(q_keywords))
                    # Prefer substantive body sentences over short heading lines
                    is_heading = (not clean_seg.endswith((".", "!", "?", ":"))) and len(clean_seg.split()) <= 8
                    effective_rank = (len(overlap) - (1.5 if is_heading else 0.0)) + score
                    matching_sentences.append((len(overlap), effective_rank, clean_seg))

            if matching_sentences:
                matching_sentences.sort(key=lambda x: (x[1], x[0]), reverse=True)
                best_overlap, best_ratio, top_sent = matching_sentences[0]
                section_words = set(re.findall(r"[a-z0-9#]+", (item.get("section_title") or "").lower()))
                chunk_words = set(re.findall(r"[a-z0-9#]+", text.lower())) | section_words
                chunk_overlap = len(chunk_words & q_keywords)

                if best_overlap >= min_overlap or chunk_overlap >= min_overlap:
                    # If the top matching line introduces a list (ends with ":"), attach its bullet items
                    combined = top_sent
                    if top_sent.rstrip().endswith(":"):
                        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
                        for li, ln in enumerate(lines):
                            if top_sent in ln:
                                list_items = []
                                for nxt in lines[li + 1 : li + 5]:
                                    if nxt.startswith(("-", "*", "•")):
                                        list_items.append(nxt)
                                    else:
                                        break
                                if list_items:
                                    combined = f"{top_sent}\n" + "\n".join(list_items)
                                break
                    elif len(matching_sentences) > 1 and matching_sentences[1][0] >= 1 and matching_sentences[1][2] != top_sent:
                        combined = f"{top_sent} {matching_sentences[1][2]}"
                    scored_snippets.append((best_overlap + best_ratio, idx + 1, f"{combined} [{idx + 1}]"))

        # Check aggregate keyword coverage across retrieved passages before answering
        if not scored_snippets:
            return LLMResponse(
                text="I couldn't find enough evidence in the selected documents to answer confidently.",
                cited_indices=[],
                is_abstention=True,
                model_name=self._model
            )

        scored_snippets.sort(key=lambda x: x[0], reverse=True)
        relevant_snippets = [s[2] for s in scored_snippets[:3]]
        cited_indices = sorted(list({s[1] for s in scored_snippets[:3]}))

        answer_text = " ".join(relevant_snippets)
        return LLMResponse(
            text=answer_text,
            cited_indices=cited_indices,
            is_abstention=False,
            model_name=self._model,
            prompt_tokens=len(question.split()) + sum(len(c.get("text", "").split()) for c in retrieved_contexts),
            completion_tokens=len(answer_text.split())
        )
