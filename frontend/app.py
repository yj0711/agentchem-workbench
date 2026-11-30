"""AgentChem Streamlit dashboard.

Talks to the FastAPI backend over HTTP. Multi-page layout: Home, Upload,
Knowledge Base, Research Chat, Dataset Analytics, Molecular Viewer, Metrics,
Architecture. Requires the 'ui' extra (streamlit, plotly, pandas).
"""
from __future__ import annotations

import os

import httpx
import streamlit as st

API = os.environ.get("AGENTCHEM_API_URL", "http://localhost:8000")
TOKEN = os.environ.get("AGENTCHEM_API_KEY", "dev-token")
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

st.set_page_config(page_title="AgentChem", page_icon="🧪", layout="wide")


def api_get(path: str) -> dict:
    return httpx.get(f"{API}{path}", headers=HEADERS, timeout=30).json()


def api_post(path: str, **kw) -> httpx.Response:
    return httpx.post(f"{API}{path}", headers=HEADERS, timeout=60, **kw)


page = st.sidebar.radio(
    "Navigate",
    ["Home", "Upload Data", "Knowledge Base", "Research Chat",
     "Dataset Analytics", "Molecular Viewer", "System Metrics", "Architecture"],
)
st.sidebar.caption(f"API: {API}")

if page == "Home":
    st.title("🧪 AgentChem")
    st.subheader("Agentic AI platform for scientific knowledge & molecular workflows")
    try:
        h = api_get("/healthz")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Documents", h.get("documents", 0))
        c2.metric("Chunks", h.get("chunks", 0))
        c3.metric("Vectors", h.get("vectors", 0))
        c4.metric("RDKit", "on" if h.get("rdkit") else "off")
    except Exception as exc:  # noqa: BLE001
        st.error(f"Backend unreachable: {exc}")
    st.markdown(
        "- **Upload** PDFs, CSVs, JSON, lab notes → chunked, embedded, provenance-tracked\n"
        "- **Ask** questions → a coordinator routes to specialized agents\n"
        "- Every answer is **grounded** with citations and a confidence score"
    )

elif page == "Upload Data":
    st.title("Upload Data")
    up = st.file_uploader("Scientific document", type=["pdf", "csv", "json", "md", "txt", "log"])
    if up and st.button("Ingest"):
        r = api_post("/upload", files={"file": (up.name, up.getvalue())})
        if r.status_code == 200:
            st.success(r.json())
        else:
            st.error(r.json())

elif page == "Knowledge Base":
    st.title("Knowledge Base")
    docs = api_get("/documents")
    if docs:
        st.dataframe(docs, use_container_width=True)
    else:
        st.info("No documents yet — upload some.")

elif page == "Research Chat":
    st.title("Research Chat")
    q = st.text_input("Ask a research question")
    smiles = st.text_input("Optional SMILES", "")
    if st.button("Ask") and q:
        r = api_post("/ask", json={"query": q, "smiles": smiles or None})
        if r.status_code != 200:
            st.error(r.json())
        else:
            ans = r.json()
            st.markdown(f"**Route:** `{ans['agent_route'][0]}` · "
                        f"**Confidence:** {ans['confidence']:.2f} · "
                        f"**Latency:** {ans['latency_ms']} ms")
            st.write(ans["answer"])
            if ans["citations"]:
                with st.expander("Sources & provenance"):
                    for c in ans["citations"]:
                        loc = f"p.{c['page']}" if c.get("page") else (c.get("section") or "")
                        st.write(f"- `{c['filename']}` {loc} — score {c['score']}")

elif page == "Dataset Analytics":
    st.title("Dataset Analytics")
    up = st.file_uploader("CSV to analyze", type=["csv"])
    q = st.text_input("Question", "Which experiment is best and are there anomalies?")
    if up and st.button("Analyze"):
        import pandas as pd

        df = pd.read_csv(up)
        response = api_post("/analyze-csv", data={"query": q},
                            files={"file": (up.name, up.getvalue(), "text/csv")})
        if response.is_success:
            st.text(response.json()["answer"])
        else:
            st.error(response.json().get("detail", "Analysis failed."))
        st.dataframe(df, use_container_width=True)
        num = df.select_dtypes("number")
        if not num.empty:
            import plotly.express as px

            st.plotly_chart(px.bar(num.reset_index(), x="index", y=num.columns[0]),
                            use_container_width=True)

elif page == "Molecular Viewer":
    st.title("Molecular Viewer")
    smiles = st.text_input("SMILES", "CC(=O)Oc1ccccc1C(=O)O")
    if st.button("Analyze molecule"):
        r = api_post("/ask", json={"query": f"analyze descriptors for {smiles}", "smiles": smiles})
        st.write(r.json().get("answer"))

elif page == "System Metrics":
    st.title("System Metrics")
    m = api_get("/metrics")
    c1, c2, c3 = st.columns(3)
    c1.metric("Requests", m.get("requests", 0))
    c2.metric("p95 latency (ms)", m.get("latency_ms_p95", 0))
    c3.metric("Tokens", m.get("total_tokens", 0))
    st.json(m.get("by_agent", {}))

elif page == "Architecture":
    st.title("Architecture")
    st.code(
        "Upload -> Ingestion (chunk/embed) -> VectorStore + SQLite provenance\n"
        "Query  -> Coordinator -> {Retrieval | CSV Analytics | Molecular | Summarizer}\n"
        "       -> Grounded Answer (citations, confidence, timeline)\n"
        "Security: auth, rate-limit, injection detection, upload validation, audit\n"
        "Observability: latency p50/p95, tokens, per-agent counts",
    )
