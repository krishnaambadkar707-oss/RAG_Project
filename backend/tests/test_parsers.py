import pytest
import os
import tempfile
from app.services.parsers.text_parser import TextParser
from app.services.parsers import get_parser

def test_markdown_parser():
    sample_md = """# Introduction
Atlas Knowledge is an enterprise RAG assistant.

## Architecture
The system employs FastAPI and React.

## Security
Server-side authorization is strictly enforced.
"""
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(sample_md)
        f_path = f.name

    try:
        parser = get_parser(f_path)
        parsed = parser.parse(f_path, "sample.md")
        assert len(parsed.pages) == 3
        assert parsed.pages[0].section_title == "Introduction"
        assert "enterprise RAG" in parsed.pages[0].text
        assert parsed.pages[1].section_title == "Architecture"
        assert parsed.pages[2].section_title == "Security"
    finally:
        os.remove(f_path)

def test_empty_file_rejection():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write("   \n  \n")
        f_path = f.name

    try:
        parser = get_parser(f_path)
        with pytest.raises(ValueError, match="couldn't extract readable text"):
            parser.parse(f_path, "empty.txt")
    finally:
        os.remove(f_path)

def test_pdf_parser_recovers_missing_eof():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    prd_path = os.path.join(root_dir, "Enterprise_RAG_Knowledge_Assistant_PRD.pdf")
    if not os.path.exists(prd_path):
        pytest.skip("Seed PRD PDF not present")

    raw = open(prd_path, "rb").read()
    # Strip trailing %%EOF to simulate a mildly truncated real-world PDF
    truncated = raw.rsplit(b"%%EOF", 1)[0]

    with tempfile.NamedTemporaryFile("wb", suffix=".pdf", delete=False) as f:
        f.write(truncated)
        tmp_pdf = f.name

    try:
        parser = get_parser(tmp_pdf)
        parsed = parser.parse(tmp_pdf, "truncated_prd.pdf")
        assert len(parsed.pages) >= 1
        assert "Atlas" in parsed.total_text
    finally:
        os.remove(tmp_pdf)

def test_pdf_parser_recovers_missing_xref_and_misnamed_files():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    prd_path = os.path.join(root_dir, "Enterprise_RAG_Knowledge_Assistant_PRD.pdf")
    if os.path.exists(prd_path):
        raw = open(prd_path, "rb").read()
        # Strip entire xref table + startxref + %%EOF (triggers pypdf 'startxref not found')
        cut = raw.rfind(b"\nxref")
        if cut > 0:
            broken = raw[:cut]
            with tempfile.NamedTemporaryFile("wb", suffix=".pdf", delete=False) as f:
                f.write(broken)
                tmp_pdf = f.name
            try:
                parsed = get_parser(tmp_pdf).parse(tmp_pdf, "no_xref.pdf")
                assert len(parsed.pages) >= 1
                assert len(parsed.total_text) > 50
            finally:
                os.remove(tmp_pdf)

    # Plain-text/markdown accidentally saved with .pdf extension
    with tempfile.NamedTemporaryFile("w", suffix=".pdf", delete=False, encoding="utf-8") as f:
        f.write("# Project PRD\n\nThis document describes the AI Interview Bot requirements.")
        tmp_txt_pdf = f.name
    try:
        parsed = get_parser(tmp_txt_pdf).parse(tmp_txt_pdf, "misnamed.pdf")
        assert "AI Interview Bot" in parsed.total_text
    finally:
        os.remove(tmp_txt_pdf)
