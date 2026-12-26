from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class ParsedPage(BaseModel):
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    text: str

class ParsedDocument(BaseModel):
    filename: str
    mime_type: str
    pages: List[ParsedPage]
    total_text: str
    metadata: Dict[str, Any] = {}

class BaseParser:
    def parse(self, file_path: str, filename: str) -> ParsedDocument:
        raise NotImplementedError
