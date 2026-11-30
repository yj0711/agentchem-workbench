from agentchem.llm.mock import MockLLM
from agentchem.rag import RAGPipeline


def test_rag_answer_has_grounded_citations(repo, embedder, store, seeded):
    rag = RAGPipeline(repo, embedder, store, MockLLM())
    ans = rag.answer("Which compound is most potent?", k=3)
    assert ans.citations
    assert all(c.filename == "assay.md" for c in ans.citations)
    assert ans.confidence > 0
    assert "candidate_x" in ans.answer.lower()


def test_empty_kb_low_confidence(repo, embedder, store):
    rag = RAGPipeline(repo, embedder, store, MockLLM())
    ans = rag.answer("anything", k=3)
    assert ans.confidence == 0.0
    assert not ans.citations
