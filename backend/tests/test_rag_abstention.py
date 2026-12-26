import pytest
from app.services.llm.mock_provider import MockLLMProvider

def test_llm_abstains_on_empty_context():
    provider = MockLLMProvider()
    resp = provider.generate_grounded_answer(
        question="What is the CEO's favorite vacation spot?",
        retrieved_contexts=[]
    )
    assert resp.is_abstention is True
    assert "couldn't find enough evidence" in resp.text
    assert len(resp.cited_indices) == 0

def test_llm_cites_available_evidence():
    provider = MockLLMProvider()
    contexts = [
        {
            "filename": "handbook.md",
            "page_or_section": "Policies",
            "text": "The company observes a flexible remote-work schedule on Fridays."
        }
    ]
    resp = provider.generate_grounded_answer(
        question="What is the remote-work policy on Fridays?",
        retrieved_contexts=contexts
    )
    assert resp.is_abstention is False
    assert "[1]" in resp.text
    assert 1 in resp.cited_indices

def test_llm_abstains_on_irrelevant_context():
    provider = MockLLMProvider()
    contexts = [
        {
            "filename": "security_compliance.txt",
            "page_or_section": "Authentication & Password Policy",
            "text": "Passwords must be at least 12 characters long and changed every 90 days."
        }
    ]
    # Irrelevant question with zero overlap
    resp = provider.generate_grounded_answer(
        question="What is the secret recipe for Martian hot chocolate on Jupiter station 9?",
        retrieved_contexts=contexts
    )
    assert resp.is_abstention is True
    assert "couldn't find enough evidence" in resp.text
    assert len(resp.cited_indices) == 0
