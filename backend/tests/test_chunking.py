import pytest
from app.services.parsers.base_parser import ParsedDocument, ParsedPage
from app.services.chunking_service import ChunkingService

def test_chunking_sliding_window_and_metadata():
    chunker = ChunkingService(chunk_size=10, chunk_overlap=3)
    text = "word1 word2 word3 word4 word5 word6 word7 word8 word9 word10 word11 word12 word13 word14 word15"
    doc = ParsedDocument(
        filename="test.txt",
        mime_type="text/plain",
        pages=[ParsedPage(page_number=1, section_title="Test Section", text=text)],
        total_text=text
    )

    chunks = chunker.chunk_document(doc)
    assert len(chunks) > 1
    assert chunks[0].page_number == 1
    assert chunks[0].section_title == "Test Section"
    assert chunks[0].content_hash is not None
    assert chunks[0].chunk_index == 0
    assert chunks[1].chunk_index == 1
    assert chunks[0].start_offset == 0
