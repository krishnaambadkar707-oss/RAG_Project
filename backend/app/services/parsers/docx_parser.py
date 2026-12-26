import os
import zipfile
import xml.etree.ElementTree as ET
from typing import List
from app.services.parsers.base_parser import BaseParser, ParsedDocument, ParsedPage

class DocxParser(BaseParser):
    def parse(self, file_path: str, filename: str) -> ParsedDocument:
        pages: List[ParsedPage] = []
        total_text_parts: List[str] = []

        try:
            # First try python-docx if installed
            import docx
            doc = docx.Document(file_path)
            current_section = "General"
            current_section_texts = []

            for p in doc.paragraphs:
                text = p.text.strip()
                if not text:
                    continue
                if p.style and p.style.name and p.style.name.startswith("Heading"):
                    if current_section_texts:
                        combined = "\n".join(current_section_texts)
                        pages.append(ParsedPage(
                            page_number=len(pages) + 1,
                            section_title=current_section,
                            text=combined
                        ))
                        total_text_parts.append(combined)
                        current_section_texts = []
                    current_section = text
                else:
                    current_section_texts.append(text)

            if current_section_texts:
                combined = "\n".join(current_section_texts)
                pages.append(ParsedPage(
                    page_number=len(pages) + 1,
                    section_title=current_section,
                    text=combined
                ))
                total_text_parts.append(combined)

        except Exception:
            # Fallback: extract directly from word/document.xml in docx zip
            try:
                with zipfile.ZipFile(file_path, "r") as z:
                    xml_content = z.read("word/document.xml")
                root = ET.fromstring(xml_content)
                namespaces = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                extracted_lines = []
                for p in root.iter(f"{{{namespaces['w']}}}p"):
                    texts = [node.text for node in p.iter(f"{{{namespaces['w']}}}t") if node.text]
                    line = "".join(texts).strip()
                    if line:
                        extracted_lines.append(line)
                
                full_text = "\n\n".join(extracted_lines)
                if full_text:
                    pages.append(ParsedPage(
                        page_number=1,
                        section_title="Document Body",
                        text=full_text
                    ))
                    total_text_parts.append(full_text)
            except Exception as e:
                raise ValueError(f"Failed to parse Word document: {str(e)}")

        total_text = "\n\n".join(total_text_parts).strip()
        if not total_text:
            raise ValueError(
                "We couldn't extract readable text from this file. "
                "Check whether it contains selectable text or try another format."
            )

        return ParsedDocument(
            filename=filename,
            mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            pages=pages,
            total_text=total_text,
            metadata={"sections_found": len(pages)}
        )
