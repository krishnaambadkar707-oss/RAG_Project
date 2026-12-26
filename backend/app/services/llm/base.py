from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel

class LLMResponse(BaseModel):
    text: str
    cited_indices: List[int]
    is_abstention: bool
    model_name: str
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None

class LLMProvider(ABC):
    @property
    @abstractmethod
    def model_name(self) -> str:
        pass

    @abstractmethod
    def generate_grounded_answer(
        self,
        question: str,
        retrieved_contexts: List[dict],
        conversation_history: Optional[List[dict]] = None
    ) -> LLMResponse:
        pass
