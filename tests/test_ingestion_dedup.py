def test_ingest_is_idempotent(ingestion):
    d1 = ingestion.ingest("notes.txt", b"candidate_x is potent")
    d2 = ingestion.ingest("notes.txt", b"candidate_x is potent")
    assert d1.doc_id == d2.doc_id
    assert ingestion.repo.count()[0] == 1
