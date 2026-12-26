import re
from typing import List
from app.services.parsers.base_parser import BaseParser, ParsedDocument, ParsedPage

class TextParser(BaseParser):
    def parse(self, file_path: str, filename: str) -> ParsedDocument:
        raw_text = ""
        for encoding in ["utf-8", "utf-8-sig", "latin-1", "cp1252"]:
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    raw_text = f.read()
                break
            except UnicodeDecodeError:
                continue

        raw_text = raw_text.strip()
        if not raw_text:
            raise ValueError(
                "We couldn't extract readable text from this file. "
                "Check whether it contains selectable text or try another format."
            )

        pages: List[ParsedPage] = []
        is_markdown = filename.lower().endswith(".md") or filename.lower().endswith(".markdown")

        if is_markdown:
            # Split sections by markdown headings
            section_pattern = re.compile(r"^(#{1,3}\s+.+)$", re.MULTILINE)
            parts = section_pattern.split(raw_text)
            
            current_title = "Overview"
            current_content = ""

            for part in parts:
                part_strip = part.strip()
                if not part_strip:
                    continue
                if section_pattern.match(part_strip):
                    if current_content:
                        pages.append(ParsedPage(
                            page_number=len(pages) + 1,
                            section_title=current_title,
                            text=current_content.strip()
                        ))
                    current_title = part_strip.lstrip("#").strip()
                    current_content = ""
                else:
                    current_content += "\n" + part_strip

            if current_content:
                pages.append(ParsedPage(
                    page_number=len(pages) + 1,
                    section_title=current_title,
                    text=current_content.strip()
                ))
        else:
            # Plain text: paragraph based chunks or full text
            paragraphs = [p.strip() for p in raw_text.split("\n\n") if p.strip()]
            if len(paragraphs) <= 1:
                pages.append(ParsedPage(
                    page_number=1,
                    section_title="Document Content",
                    text=raw_text
                ))
            else:
                for idx, para in enumerate(paragraphs):
                    pages.append(ParsedPage(
                        page_number=idx + 1,
                        section_title=f"Section {idx + 1}",
                        text=para
                    ))

        return ParsedDocument(
            filename=filename,
            mime_type="text/markdown" if is_markdown else "text/plain",
            pages=pages,
            total_text=raw_text,
            metadata={"format": "markdown" if is_markdown else "plain_text"}
        )
