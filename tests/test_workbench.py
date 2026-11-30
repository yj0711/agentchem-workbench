"""Regression tests for evidence, file-specific analytics and run metrics."""
import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agentchem.backend import app as backend
from agentchem.backend.container import Container
from agentchem.core.config import settings
from agentchem.observability.metrics import Metrics

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "db_path", str(tmp_path / "workspace.db"))
    monkeypatch.setattr(backend, "container", Container())
    with TestClient(backend.app, headers={"Authorization": f"Bearer {settings.api_key}"}) as http:
        yield http


def test_research_desk_and_source_evidence(client):
    note = b"The calibration notebook records a sapphire reference at station Delta."
    query = {"query": "What reference does the calibration notebook record?"}
    assert "Research desk" in client.get("/").text
    for asset in ("desk.css", "desk.js"):
        assert client.get("/workbench-assets/" + asset).is_success
    empty = client.post("/ask", json=query).json()
    assert empty["confidence"] == 0 and empty["citations"] == []
    first = client.post("/upload", files={"file": ("calibration.txt", note)}).json()
    duplicate = client.post("/upload", files={"file": ("calibration.txt", note)}).json()
    assert duplicate["doc_id"] == first["doc_id"] and duplicate["deduplicated"]
    result = client.post("/ask", json=query).json()
    assert result["citations"][0]["excerpt"] == note.decode()
    assert result["citations"][0]["filename"] == "calibration.txt"
    assert result["agent_route"][0] == "research_retrieval"


def test_dataset_question_uses_selected_file(client):
    raw = (ROOT / "sample_data/experiments.csv").read_bytes()
    for direction, expected_row in (("lowest", "E5"), ("highest", "E6")):
        result = client.post("/analyze-csv", files={"file": ("experiments.csv", raw)},
                             data={"query": f"Which experiment has the {direction} IC50?"})
        assert result.is_success, result.text
        run = result.json()
        assert run["agent_route"][0] == "csv_analytics"
        assert expected_row in run["answer"].splitlines()[1]
        assert run["dataset"] == {"filename": "experiments.csv",
                                  "sha256": hashlib.sha256(raw).hexdigest()}
    assert client.get("/metrics").json()["requests"] == 2
    assert client.get("/documents").json() == []
    assert client.post("/analyze-csv", files={"file": ("data.csv", raw)},
                       data={"query": "summary"}, headers={"Authorization": "invalid"}).status_code == 401


def test_p95_nearest_rank_for_small_samples():
    metrics = Metrics()
    for value in (10, 100):
        metrics.record("retrieval", value, 0)
    assert metrics.snapshot()["latency_ms_p95"] == 100
