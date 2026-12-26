import hashlib
import uuid
import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.services.parsers.base_parser import ParsedDocument, ParsedPage
from app.config import settings

class ChunkItem(BaseModel):
    chunk_id: str
    chunk_index: int
    text: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    start_offset: int
    end_offset: int
    content_hash: str
    ingestion_version: str = "v1.0"

class ChunkingService:
    def __init__(self, chunk_size: int = settings.CHUNK_SIZE, chunk_overlap: int = settings.CHUNK_OVERLAP):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def clean_text(self, text: str) -> str:
        # Normalize whitespace while preserving line boundaries for markdown and paragraphs
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def chunk_document(self, parsed_doc: ParsedDocument) -> List[ChunkItem]:
        chunks: List[ChunkItem] = []
        global_chunk_index = 0
        overall_offset = 0

        for page in parsed_doc.pages:
            cleaned = self.clean_text(page.text)
            if not cleaned:
                continue

            words = re.split(r"\s+", cleaned)
            words = [w for w in words if w]
            
            # If the page/section is smaller than or equal to chunk_size (in words ~400-500 words), take as single chunk
            if len(words) <= self.chunk_size:
                content_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
                chunk_id = str(uuid.uuid4())
                chunks.append(ChunkItem(
                    chunk_id=chunk_id,
                    chunk_index=global_chunk_index,
                    text=cleaned,
                    page_number=page.page_number,
                    section_title=page.section_title,
                    start_offset=overall_offset,
                    end_offset=overall_offset + len(cleaned),
                    content_hash=content_hash,
                    ingestion_version="v1.0"
                ))
                global_chunk_index += 1
                overall_offset += len(cleaned) + 2
            else:
                # Sliding window chunking with word boundary and overlap
                start_idx = 0
                step = self.chunk_size - self.chunk_overlap
                if step <= 0:
                    step = max(1, self.chunk_size // 2)

                while start_idx < len(words):
                    chunk_words = words[start_idx : start_idx + self.chunk_size]
                    chunk_text = " ".join(chunk_words).strip()
                    if chunk_text:
                        content_hash = hashlib.sha256(chunk_text.encode("utf-8")).hexdigest()
                        chunk_id = str(uuid.uuid4())
                        chunks.append(ChunkItem(
                            chunk_id=chunk_id,
                            chunk_index=global_chunk_index,
                            text=chunk_text,
                            page_number=page.page_number,
                            section_title=page.section_title,
                            start_offset=overall_offset,
                            end_offset=overall_offset + len(chunk_text),
                            content_hash=content_hash,
                            ingestion_version="v1.0"
                        ))
                        global_chunk_index += 1
                        overall_offset += len(chunk_text) + 2

                    if start_idx + self.chunk_size >= len(words):
                        break
                    start_idx += step

        return chunks
