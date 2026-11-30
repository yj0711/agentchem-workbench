from agentchem.core.models import Chunk, DocType, Document


def test_document_roundtrip(repo):
    doc = Document(doc_id="d1", filename="a.md", doc_type=DocType.MARKDOWN,
                   n_chunks=2, sha256="abc")
    repo.add_document(doc)
    assert repo.document_by_hash("abc").doc_id == "d1"
    assert len(repo.list_documents()) == 1


def test_chunk_roundtrip(repo):
    repo.add_chunks([Chunk(chunk_id="c1", doc_id="d1", filename="a.md", ordinal=0, text="hi")])
    assert repo.get_chunk("c1").text == "hi"
    assert repo.count() == (0, 1)
