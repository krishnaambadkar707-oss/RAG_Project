import io
import re
import zlib
from typing import List
from app.services.parsers.base_parser import BaseParser, ParsedDocument, ParsedPage


class PDFParser(BaseParser):
    """
    Resilient multi-tier PDF text extractor:
    1. pypdf with strict=False (plus %%EOF repair and per-page recovery)
    2. pdfminer.six fallback (handles malformed xref/stream tables)
    3. Optional PyMuPDF (fitz) fallback if installed
    4. Raw FlateDecode stream text recovery as last resort
    """

    def _extract_with_pypdf(self, raw_bytes: bytes) -> List[ParsedPage]:
        import pypdf

        pages: List[ParsedPage] = []
        last_err = None
        candidates = [raw_bytes]
        if b"%%EOF" not in raw_bytes[-1024:]:
            candidates.append(raw_bytes + b"\n%%EOF\n")

        for blob in candidates:
            try:
                reader = pypdf.PdfReader(io.BytesIO(blob), strict=False)
                if getattr(reader, "is_encrypted", False):
                    try:
                        reader.decrypt("")
                    except Exception:
                        pass

                for idx, page in enumerate(reader.pages):
                    try:
                        page_text = (page.extract_text() or "").strip()
                    except Exception:
                        page_text = ""
                    if page_text:
                        pages.append(ParsedPage(
                            page_number=idx + 1,
                            section_title=f"Page {idx + 1}",
                            text=page_text
                        ))
                if pages:
                    return pages
            except Exception as e:
                last_err = e

        if last_err and not pages:
            raise last_err
        return pages

    def _extract_with_pdfminer(self, raw_bytes: bytes) -> List[ParsedPage]:
        from pdfminer.high_level import extract_pages
        from pdfminer.layout import LTTextContainer

        pages: List[ParsedPage] = []
        for idx, page_layout in enumerate(extract_pages(io.BytesIO(raw_bytes))):
            parts: List[str] = []
            for element in page_layout:
                if isinstance(element, LTTextContainer):
                    txt = element.get_text().strip()
                    if txt:
                        parts.append(txt)
            combined = "\n".join(parts).strip()
            if combined:
                pages.append(ParsedPage(
                    page_number=idx + 1,
                    section_title=f"Page {idx + 1}",
                    text=combined
                ))
        return pages

    def _extract_with_fitz(self, raw_bytes: bytes) -> List[ParsedPage]:
        import fitz  # PyMuPDF (optional)

        pages: List[ParsedPage] = []
        with fitz.open(stream=raw_bytes, filetype="pdf") as doc:
            for idx, page in enumerate(doc):
                txt = (page.get_text("text") or "").strip()
                if txt:
                    pages.append(ParsedPage(
                        page_number=idx + 1,
                        section_title=f"Page {idx + 1}",
                        text=txt
                    ))
        return pages

    def _extract_raw_streams(self, raw_bytes: bytes) -> List[ParsedPage]:
        """Last-resort recovery for truncated PDFs with valid FlateDecode text streams."""
        extracted_chunks: List[str] = []
        for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw_bytes, re.DOTALL):
            data = match.group(1)
            decompressed = None
            for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
                try:
                    decompressed = zlib.decompress(data, wbits)
                    break
                except Exception:
                    continue
            if not decompressed:
                continue
            # Extract parenthesized PDF literal strings inside text objects
            if b"BT" not in decompressed and b"Tj" not in decompressed and b"TJ" not in decompressed:
                continue
            literals = re.findall(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", decompressed)
            words: List[str] = []
            for lit in literals:
                try:
                    s = lit.decode("latin-1")
                    s = s.replace("\\n", "\n").replace("\\r", " ").replace("\\t", " ")
                    s = re.sub(r"\\([()\\])", r"\1", s)
                    if any(ch.isalpha() for ch in s):
                        words.append(s)
                except Exception:
                    continue
            block = re.sub(r"[ \t]+", " ", " ".join(words)).strip()
            if len(block) >= 20:
                extracted_chunks.append(block)

        if not extracted_chunks:
            return []
        return [ParsedPage(
            page_number=1,
            section_title="Recovered Content",
            text="\n\n".join(extracted_chunks)
        )]

    def parse(self, file_path: str, filename: str) -> ParsedDocument:
        with open(file_path, "rb") as f:
            raw_bytes = f.read()

        if not raw_bytes:
            raise ValueError(
                "We couldn't extract readable text from this file. "
                "Check whether it contains selectable text or try another format."
            )

        pages: List[ParsedPage] = []
        errors: List[str] = []

        # 1. Primary: pypdf (strict=False + EOF repair + per-page tolerance)
        try:
            pages = self._extract_with_pypdf(raw_bytes)
        except Exception as e:
            errors.append(f"pypdf: {e}")

        # 2. Fallback: pdfminer.six
        if not pages:
            try:
                pages = self._extract_with_pdfminer(raw_bytes)
            except Exception as e:
                errors.append(f"pdfminer: {e}")

        # 3. Optional fallback: PyMuPDF (if installed)
        if not pages:
            try:
                pages = self._extract_with_fitz(raw_bytes)
            except ImportError:
                pass
            except Exception as e:
                errors.append(f"fitz: {e}")

        # 4. Last-resort fallback: raw FlateDecode stream recovery
        if not pages:
            try:
                pages = self._extract_raw_streams(raw_bytes)
            except Exception as e:
                errors.append(f"raw_stream: {e}")

        total_text = "\n\n".join(p.text for p in pages).strip()
        if not total_text:
            detail = f" ({errors[0]})" if errors else ""
            raise ValueError(
                "We couldn't extract readable text from this PDF"
                f"{detail}. Check whether it contains selectable text, isn't corrupted/truncated, or try re-saving/converting it to PDF or TXT."
            )

        return ParsedDocument(
            filename=filename,
            mime_type="application/pdf",
            pages=pages,
            total_text=total_text,
            metadata={"page_count": len(pages)}
        )
