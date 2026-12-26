import re
import httpx
from typing import List, Optional
from app.services.llm.base import LLMProvider, LLMResponse
from app.config import settings

class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str = settings.GEMINI_API_KEY, model: str = settings.GEMINI_CHAT_MODEL):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or "gemini-1.5-flash"

    @property
    def model_name(self) -> str:
        return f"google/{self.model}"

    def generate_grounded_answer(
        self,
        question: str,
        retrieved_contexts: List[dict],
        conversation_history: Optional[List[dict]] = None
    ) -> LLMResponse:
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured in .env")

        if not retrieved_contexts:
            return LLMResponse(
                text="I couldn't find enough evidence in the selected documents to answer confidently.",
                cited_indices=[],
                is_abstention=True,
                model_name=self.model_name
            )

        context_blocks = []
        for idx, item in enumerate(retrieved_contexts):
            context_blocks.append(
                f"[Source {idx + 1}] (Document: {item.get('filename')}, Page/Section: {item.get('page_or_section')}):\n"
                f"{item.get('text')}\n"
            )

        joined_context = "\n".join(context_blocks)
        prompt = (
            f"You are Atlas Knowledge, an enterprise knowledge assistant.\n"
            f"STRICT RULES:\n"
            f"1. Answer ONLY using the facts from RETRIEVED SOURCES.\n"
            f"2. Cite evidence using bracketed numbers e.g. [1], [2].\n"
            f"3. If insufficient evidence exists, output exactly: 'I couldn't find enough evidence in the selected documents to answer confidently.'\n\n"
            f"RETRIEVED SOURCES:\n{joined_context}\n\n"
            f"QUESTION:\n{question}\n\n"
            f"ANSWER:"
        )

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.0, "maxOutputTokens": 1000}
        }

        with httpx.Client(timeout=45.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            if candidates:
                answer_text = candidates[0]["content"]["parts"][0]["text"].strip()
            else:
                answer_text = "I couldn't find enough evidence in the selected documents to answer confidently."

        is_abstention = "couldn't find enough evidence" in answer_text.lower()
        matches = re.findall(r"\[(\d+)\]", answer_text)
        cited_indices = [int(m) for m in matches if m.isdigit()]

        return LLMResponse(
            text=answer_text,
            cited_indices=list(set(cited_indices)),
            is_abstention=is_abstention,
            model_name=self.model_name
        )
