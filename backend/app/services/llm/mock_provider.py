import math
import re
from collections import Counter
from typing import List, Optional
from app.services.llm.base import LLMProvider, LLMResponse

STOP_WORDS = {
    "what", "is", "are", "was", "were", "the", "how", "do", "does", "did",
    "to", "a", "an", "of", "and", "or", "in", "for", "on", "with", "by",
    "from", "at", "as", "can", "could", "should", "would", "will", "you",
    "tell", "me", "about", "this", "that", "these", "those", "there", "their",
    "it", "its", "be", "have", "has", "had", "when", "where", "which", "who",
    "why", "explain", "describe", "give", "show", "exact", "specific",
    "summarize", "summarized", "summarise", "summarised", "summary",
    "overview", "highlights", "tldr", "recap", "please", "document", "file", "pdf"
}

SUMMARY_TRIGGERS = {
    "summarize", "summarized", "summarise", "summarised", "summary",
    "overview", "highlights", "tldr", "recap"
}

class MockLLMProvider(LLMProvider):
    """
    Extractive grounded LLM simulation engine for local zero-cost execution, testing,
    and reliable offline demos. Uses IDF-weighted keyword matching, deduplicates
    repeated headers, and enforces strict abstention.
    """
    def __init__(self, model_name: str = "atlas-grounded-synthesizer-v1"):
        self._model = model_name

    @property
    def model_name(self) -> str:
        return self._model

    @staticmethod
    def _is_boilerplate_header(text: str) -> bool:
        low = text.lower().strip()
        if re.search(r"\bpage\s+\d+\b", low) and len(text.split()) <= 10:
            return True
        if not text.endswith((".", "!", "?", ":")) and len(text.split()) <= 8:
            return True
        return False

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
        is_summary = bool(q_words & SUMMARY_TRIGGERS)
        q_keywords = {w for w in q_words if w not in STOP_WORDS and len(w) > 1}
        if not q_keywords:
            q_keywords = q_words

        # Require meaningful overlap to avoid citing unrelated chunks
        min_overlap = 1 if (is_summary or len(q_keywords) <= 2) else 2

        # Compute document-frequency across retrieved chunks so generic corpus words
        # (like "atlas" or "knowledge") don't drown out specific query terms.
        n_docs = len(retrieved_contexts)
        df = Counter()
        for item in retrieved_contexts:
            fn_text = (item.get("filename") or "").replace("_", " ").replace("-", " ")
            chunk_terms = set(re.findall(r"[a-z0-9#]+", (item.get("text", "") + " " + (item.get("section_title") or "") + " " + fn_text).lower()))
            for kw in q_keywords:
                if kw in chunk_terms:
                    df[kw] += 1

        idf = {kw: math.log((n_docs + 1.0) / (df[kw] + 1.0)) + 1.0 for kw in q_keywords}

        scored_snippets = []
        seen_normalized = set()

        for idx, item in enumerate(retrieved_contexts):
            text = item.get("text", "")
            fn_text = (item.get("filename") or "").replace("_", " ").replace("-", " ")
            fn_words = set(re.findall(r"[a-z0-9#]+", fn_text.lower()))
            fn_matches = len(fn_words & q_keywords)

            # Split cleanly on sentence endings and line breaks so bullet items stay crisp
            segments = re.split(r"(?<=[.!?])\s+|\n+", text)
            matching_sentences = []
            substantive_sentences = []

            for seg in segments:
                clean_seg = re.sub(r"\s+", " ", seg.strip().lstrip("-*• ").strip())
                if len(clean_seg) < 12:
                    continue
                is_header = self._is_boilerplate_header(clean_seg)
                if not is_header:
                    substantive_sentences.append(clean_seg)
                seg_words = set(re.findall(r"[a-z0-9#]+", clean_seg.lower()))
                overlap = seg_words & q_keywords
                if overlap:
                    idf_score = sum(idf[w] for w in overlap)
                    coverage = len(overlap) / max(1, len(q_keywords))
                    effective_rank = idf_score + coverage - (2.0 if is_header else 0.0)
                    matching_sentences.append((len(overlap), effective_rank, clean_seg))

            if is_summary and fn_matches >= 1 and substantive_sentences:
                # For summary queries targeting a matched document filename, synthesize key points cleanly
                chosen = []
                for sent in (
                    [s[2] for s in sorted(matching_sentences, key=lambda x: (x[1], x[0]), reverse=True) if not self._is_boilerplate_header(s[2])]
                    + substantive_sentences
                ):
                    norm = re.sub(r"\W+", "", sent.lower())[:80]
                    if norm not in seen_normalized and sent not in chosen:
                        seen_normalized.add(norm)
                        chosen.append(sent)
                    if len(chosen) >= 3:
                        break
                if chosen:
                    scored_snippets.append((10.0 + fn_matches - idx * 0.1, idx + 1, f"{' '.join(chosen)} [{idx + 1}]"))
                continue

            if matching_sentences:
                matching_sentences.sort(key=lambda x: (x[1], x[0]), reverse=True)
                best_overlap, best_rank, top_sent = matching_sentences[0]
                section_words = set(re.findall(r"[a-z0-9#]+", (item.get("section_title") or "").lower()))
                chunk_words = set(re.findall(r"[a-z0-9#]+", text.lower())) | section_words | fn_words
                chunk_overlap = len(chunk_words & q_keywords)

                if best_overlap >= min_overlap or chunk_overlap >= min_overlap:
                    # Skip pure boilerplate header snippets when better content exists
                    if self._is_boilerplate_header(top_sent) and best_overlap < min_overlap:
                        continue

                    norm_key = re.sub(r"\W+", "", top_sent.lower())[:80]
                    if norm_key in seen_normalized:
                        continue
                    seen_normalized.add(norm_key)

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
                    elif len(matching_sentences) > 1 and not self._is_boilerplate_header(matching_sentences[1][2]) and matching_sentences[1][2] != top_sent:
                        combined = f"{top_sent} {matching_sentences[1][2]}"

                    scored_snippets.append((best_rank, idx + 1, f"{combined} [{idx + 1}]"))

        if not scored_snippets:
            return LLMResponse(
                text="I couldn't find enough evidence in the selected documents to answer confidently.",
                cited_indices=[],
                is_abstention=True,
                model_name=self._model
            )

        scored_snippets.sort(key=lambda x: x[0], reverse=True)
        top_score = scored_snippets[0][0]
        # Keep only strongly relevant passages so low-scoring unrelated chunks don't tag along
        filtered_snippets = [s for s in scored_snippets if s[0] >= top_score * 0.65][:3]
        relevant_snippets = [s[2] for s in filtered_snippets]
        cited_indices = sorted(list({s[1] for s in filtered_snippets}))

        answer_text = " ".join(relevant_snippets)
        return LLMResponse(
            text=answer_text,
            cited_indices=cited_indices,
            is_abstention=False,
            model_name=self._model,
            prompt_tokens=len(question.split()) + sum(len(c.get("text", "").split()) for c in retrieved_contexts),
            completion_tokens=len(answer_text.split())
        )
