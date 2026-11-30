from agentchem.ingestion.chunker import chunk_text


def test_tracks_sections():
    text = "# Intro\nhello world\n# Methods\nwe did science here"
    chunks = chunk_text(text, chunk_size=10, overlap=0)
    sections = {c.section for c in chunks}
    assert "Intro" in sections and "Methods" in sections


def test_tracks_pages():
    text = "[[page:1]]\nalpha content\n[[page:2]]\nbeta content"
    chunks = chunk_text(text, chunk_size=5, overlap=0)
    pages = {c.page for c in chunks}
    assert 1 in pages and 2 in pages


def test_non_empty():
    chunks = chunk_text("just some plain text without headings", chunk_size=1000)
    assert len(chunks) == 1


def test_overlap_stays_within_the_cited_page_and_section():
    text = "[[page:1]]\n# Alpha\nfirst record\n# Beta\nsecond record\n[[page:2]]\nthird record"
    chunks = chunk_text(text, chunk_size=100, overlap=20)
    assert [(c.page, c.section, c.text) for c in chunks] == [
        (1, "Alpha", "# Alpha\nfirst record"),
        (1, "Beta", "# Beta\nsecond record"),
        (2, None, "third record"),
    ]
