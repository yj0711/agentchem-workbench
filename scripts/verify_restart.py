"""Verify persisted AgentChem citations using fresh command-line processes."""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUESTION = "What do the lab notes say about candidate_x solubility?"


def check(folder):
    db = folder / "restart.db"
    env = {k: v for k, v in os.environ.items() if not k.startswith("AGENTCHEM_")}
    env.update(AGENTCHEM_DB_PATH=str(db), AGENTCHEM_LLM_PROVIDER="mock",
               AGENTCHEM_EMBED_PROVIDER="mock", AGENTCHEM_VECTOR_BACKEND="numpy",
               PYTHONUTF8="1")
    src = str(ROOT / "src")
    env["PYTHONPATH"] = os.pathsep.join(filter(None, (src, env.get("PYTHONPATH"))))

    def cli(*args):
        subprocess.run([sys.executable, "-m", "agentchem.cli", *args],
                       cwd=folder, env=env, check=True, timeout=120)

    cli("seed")
    runs = []
    for name in ("first", "reopened"):
        record = folder / (name + ".json")
        cli("ask", QUESTION, "--no-auto-seed", "--record", str(record))
        runs.append(json.loads(record.read_text(encoding="utf-8")))
    before, after = runs
    citations = after["citations"]
    if not citations or before["citations"] != citations or before["answer"] != after["answer"]:
        raise ValueError("Answer or ordered evidence changed between fresh processes.")
    if "lab_notes.txt" not in {c["filename"] for c in citations}:
        raise ValueError("Expected lab_notes.txt among the cited passages.")
    con = sqlite3.connect(db)
    try:
        for cite in citations:
            stored = con.execute("SELECT filename, text FROM chunks WHERE chunk_id=?",
                                 (cite["chunk_id"],)).fetchone()
            if stored != (cite["filename"], cite["excerpt"]):
                raise ValueError(f"Citation differs from stored text: {cite['chunk_id']}")
    finally:
        con.close()
    print(f"PASS: both processes returned the same answer and {len(citations)} verified passages.")
    return {"question": QUESTION, "first": before, "reopened": after}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Save both answer records in one JSON file.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        report = check(Path(temporary))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
