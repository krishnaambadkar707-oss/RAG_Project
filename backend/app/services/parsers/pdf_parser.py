import io
import re
import zlib
from typing import List
from app.services.parsers.base_parser import BaseParser, ParsedDocument, ParsedPage


class PDFParser(BaseParser):
    """
    Resilient multi-tier PDF text extractor:
    0. Magic-byte detection (handles DOCX/ZIP or plain text saved with a .pdf extension)
    1. pypdf with strict=False, prefix/EOF repair, owner-password decrypt, and per-page recovery
    2. PyMuPDF (fitz) fallback if installed (repairs missing startxref / broken streams)
    3. pdfminer.six fallback (handles malformed xref/object tables in pure Python)
    4. Raw PDF stream & BT..ET text operator recovery (zlib + uncompressed, literal + hex strings)
    """

    def _extract_with_pypdf(self, raw_bytes: bytes) -> List[ParsedPage]:
        import pypdf

        pages: List[ParsedPage] = []
        last_err = None

        # Strip any accidental leading garbage/BOM before %PDF-
        pdf_idx = raw_bytes.find(b"%PDF-")
        cleaned = raw_bytes[pdf_idx:] if pdf_idx > 0 else raw_bytes

        candidates = [cleaned]
        if b"%%EOF" not in cleaned[-1024:]:
            candidates.append(cleaned + b"\n%%EOF\n")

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

    def _extract_with_fitz(self, raw_bytes: bytes) -> List[ParsedPage]:
        import fitz  # PyMuPDF

        pdf_idx = raw_bytes.find(b"%PDF-")
        cleaned = raw_bytes[pdf_idx:] if pdf_idx > 0 else raw_bytes

        pages: List[ParsedPage] = []
        with fitz.open(stream=cleaned, filetype="pdf") as doc:
            if doc.is_encrypted:
                doc.authenticate("")
            for idx, page in enumerate(doc):
                txt = (page.get_text("text") or "").strip()
                if txt:
                    pages.append(ParsedPage(
                        page_number=idx + 1,
                        section_title=f"Page {idx + 1}",
                        text=txt
                    ))
        return pages

    def _extract_with_pdfminer(self, raw_bytes: bytes) -> List[ParsedPage]:
        from pdfminer.high_level import extract_pages
        from pdfminer.layout import LTTextContainer

        pdf_idx = raw_bytes.find(b"%PDF-")
        cleaned = raw_bytes[pdf_idx:] if pdf_idx > 0 else raw_bytes

        pages: List[ParsedPage] = []
        for idx, page_layout in enumerate(extract_pages(io.BytesIO(cleaned))):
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

    @staticmethod
    def _decode_pdf_text_bytes(content: bytes) -> str:
        """Extract readable text from literal (...) and hex <...> PDF text operators."""
        pieces: List[str] = []

        # Literal strings: (Hello world)
        for lit in re.findall(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", content):
            try:
                s = lit.decode("latin-1")
                s = s.replace("\\n", "\n").replace("\\r", " ").replace("\\t", " ")
                s = re.sub(r"\\([()\\])", r"\1", s)
                s = s.strip()
                if s and any(ch.isalpha() for ch in s):
                    pieces.append(s)
            except Exception:
                continue

        # Hex strings: <FEFF...> (UTF-16BE) or ASCII hex <48656C6C6F>
        for hx in re.findall(rb"<([0-9A-Fa-f\s]{4,})>", content):
            try:
                raw_hx = re.sub(rb"\s+", b"", hx)
                if len(raw_hx) % 2 == 1:
                    raw_hx += b"0"
                decoded_bytes = bytes.fromhex(raw_hx.decode("ascii"))
                if decoded_bytes.startswith(b"\xfe\xff"):
                    s = decoded_bytes[2:].decode("utf-16-be", errors="ignore")
                else:
                    s = decoded_bytes.decode("latin-1", errors="ignore")
                s = "".join(ch for ch in s if ch.isprintable() or ch in "\n\t ").strip()
                if s and sum(ch.isalnum() for ch in s) >= 2:
                    pieces.append(s)
            except Exception:
                continue

        text = re.sub(r"[ \t]+", " ", " ".join(pieces)).strip()
        return text

    def _extract_raw_streams(self, raw_bytes: bytes) -> List[ParsedPage]:
        """Last-resort recovery for PDFs missing startxref/trailer or truncated streams."""
        extracted_chunks: List[str] = []

        # Check both compressed and uncompressed stream blocks (lenient whitespace)
        for match in re.finditer(rb"stream[\r\n]+(.*?)[\r\n]*endstream", raw_bytes, re.DOTALL):
            data = match.group(1)
            candidates = [data]
            for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
                try:
                    candidates.insert(0, zlib.decompress(data, wbits))
                    break
                except Exception:
                    continue

            for buf in candidates:
                if b"BT" not in buf and b"Tj" not in buf and b"TJ" not in buf:
                    continue
                block = self._decode_pdf_text_bytes(buf)
                if len(block) >= 20:
                    extracted_chunks.append(block)
                    break

        # Also check raw uncompressed BT..ET blocks outside stream markers
        if not extracted_chunks:
            for match in re.finditer(rb"BT\b(.*?)\bET", raw_bytes, re.DOTALL):
                block = self._decode_pdf_text_bytes(match.group(1))
                if len(block) >= 15:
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

        # 0a. Magic-byte check: DOCX/ZIP renamed to .pdf
        if raw_bytes.startswith(b"PK\x03\x04"):
            from app.services.parsers.docx_parser import DocxParser
            return DocxParser().parse(file_path, filename)

        # 0b. Magic-byte check: plain text / markdown / HTML saved with a .pdf extension
        if b"%PDF-" not in raw_bytes[:1024]:
            sample = raw_bytes[:4096]
            if b"\x00" not in sample:
                try:
                    text = raw_bytes.decode("utf-8").strip()
                except UnicodeDecodeError:
                    text = ""
                if text and sum(ch.isprintable() or ch in "\r\n\t" for ch in text[:500]) / min(len(text), 500) > 0.9:
                    from app.services.parsers.text_parser import TextParser
                    return TextParser().parse(file_path, filename)

        pages: List[ParsedPage] = []
        errors: List[str] = []

        # 1. Primary: pypdf (strict=False + prefix/EOF repair + per-page tolerance)
        try:
            pages = self._extract_with_pypdf(raw_bytes)
        except Exception as e:
            errors.append(f"pypdf: {e}")

        # 2. Fallback: PyMuPDF (handles missing startxref & damaged PDFs cleanly)
        if not pages:
            try:
                pages = self._extract_with_fitz(raw_bytes)
            except ImportError:
                pass
            except Exception as e:
                errors.append(f"fitz: {e}")

        # 3. Fallback: pdfminer.six
        if not pages:
            try:
                pages = self._extract_with_pdfminer(raw_bytes)
            except ImportError:
                pass
            except Exception as e:
                errors.append(f"pdfminer: {e}")

        # 4. Last-resort fallback: raw FlateDecode & BT..ET stream recovery
        if not pages:
            try:
                pages = self._extract_raw_streams(raw_bytes)
            except Exception as e:
                errors.append(f"raw_stream: {e}")

        total_text = "\n\n".join(p.text for p in pages).strip()
        if not total_text:
            header_hex = raw_bytes[:8].hex()
            header_ascii = "".join(chr(b) if 32 <= b < 127 else "." for b in raw_bytes[:8])
            detail = "; ".join(errors) if errors else "no text layer found"
            raise ValueError(
                f"We couldn't extract readable text from this PDF ({len(raw_bytes)} bytes, header={header_ascii}/{header_hex}; {detail}). "
                "Check whether it is a valid selectable-text PDF (not corrupted or image-only), or try re-exporting it as PDF/DOCX/TXT."
            )

        return ParsedDocument(
            filename=filename,
            mime_type="application/pdf",
            pages=pages,
            total_text=total_text,
            metadata={"page_count": len(pages)}
        )
