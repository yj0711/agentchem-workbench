def test_routes_csv_query_to_analytics(orchestrator):
    csv = b"experiment_id,ic50_nm\nE1,120\nE2,12\nE3,9800\n"
    ans = orchestrator.handle("Which experiment has the best ic50 and any anomalies?",
                              {"csv_bytes": csv})
    assert ans.agent_route[0] == "csv_analytics"
    assert "anomal" in ans.answer.lower() or "Analyzed" in ans.answer


def test_routes_knowledge_query_to_retrieval(orchestrator):
    ans = orchestrator.handle("Summarize the assay findings")
    assert ans.agent_route[0] in ("document_summarizer", "research_retrieval")
    assert ans.citations


def test_route_includes_timeline(orchestrator):
    ans = orchestrator.handle("What compound is most potent?")
    assert ans.steps
    assert ans.latency_ms >= 0
