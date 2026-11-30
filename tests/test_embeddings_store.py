import numpy as np

from agentchem.embeddings.hashing import HashingEmbedder
from agentchem.vectorstore.numpy_store import NumpyVectorStore


def test_embeddings_normalized():
    emb = HashingEmbedder(dim=128).embed(["hello world", "science"])
    norms = np.linalg.norm(emb, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-5)


def test_store_retrieves_most_similar():
    emb = HashingEmbedder(dim=256)
    vecs = emb.embed(["kinase inhibition assay", "quarterly financial report"])
    store = NumpyVectorStore()
    store.add(["a", "b"], vecs)
    q = emb.embed(["kinase assay"])[0]
    top = store.search(q, k=1)
    assert top[0][0] == "a"
