import pytest

from agentchem.agents import Orchestrator
from agentchem.database import MetadataRepository
from agentchem.embeddings.hashing import HashingEmbedder
from agentchem.ingestion import IngestionService
from agentchem.llm.mock import MockLLM
from agentchem.vectorstore.numpy_store import NumpyVectorStore

SAMPLE_MD = b"""# Kinase Assay
Candidate_x showed the most potent inhibition with an IC50 near 12 nM.
Aspirin remains highly soluble but weakly potent.
"""
SAMPLE_CSV = b"""experiment_id,compound,ic50_nm
E1,aspirin,120
E2,ibuprofen,90
E3,candidate_x,12
"""


@pytest.fixture
def repo(tmp_path):
    return MetadataRepository(tmp_path / "t.db")


@pytest.fixture
def embedder():
    return HashingEmbedder(dim=256)


@pytest.fixture
def store():
    return NumpyVectorStore()


@pytest.fixture
def ingestion(repo, embedder, store):
    return IngestionService(repo, embedder, store)


@pytest.fixture
def seeded(ingestion):
    ingestion.ingest("assay.md", SAMPLE_MD)
    return ingestion


@pytest.fixture
def orchestrator(repo, embedder, store, seeded):
    return Orchestrator(repo, embedder, store, MockLLM())
