import os
from app.services.parsers.base_parser import BaseParser, ParsedDocument, ParsedPage
from app.services.parsers.pdf_parser import PDFParser
from app.services.parsers.docx_parser import DocxParser
from app.services.parsers.text_parser import TextParser

def get_parser(filename: str) -> BaseParser:
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        return PDFParser()
    elif ext in [".docx", ".doc"]:
        return DocxParser()
    elif ext in [".txt", ".md", ".markdown", ".csv", ".json"]:
        return TextParser()
    else:
        raise ValueError(f"Unsupported file format '{ext}'. Supported formats: PDF, DOCX, TXT, Markdown.")
