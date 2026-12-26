import os
from typing import List
from app.services.parsers.base_parser import BaseParser, ParsedDocument, ParsedPage

class PDFParser(BaseParser):
    def parse(self, file_path: str, filename: str) -> ParsedDocument:
        pages: List[ParsedPage] = []
        total_text_parts: List[str] = []

        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            for idx, page in enumerate(reader.pages):
                page_text = page.extract_text() or ""
                page_text = page_text.strip()
                if page_text:
                    pages.append(ParsedPage(
                        page_number=idx + 1,
                        section_title=f"Page {idx + 1}",
                        text=page_text
                    ))
                    total_text_parts.append(page_text)
        except Exception as e:
            # Fallback or re-raise
            raise ValueError(f"Failed to parse PDF document: {str(e)}")

        total_text = "\n\n".join(total_text_parts).strip()
        if not total_text:
            raise ValueError(
                "We couldn't extract readable text from this file. "
                "Check whether it contains selectable text or try another format."
            )

        return ParsedDocument(
            filename=filename,
            mime_type="application/pdf",
            pages=pages,
            total_text=total_text,
            metadata={"page_count": len(pages)}
        )
