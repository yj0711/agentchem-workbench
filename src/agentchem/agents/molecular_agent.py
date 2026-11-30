"""Handles SMILES / molecular questions via the MolecularService."""
from __future__ import annotations

import re

from agentchem.agents.base import Agent, AgentContext, AgentResult
from agentchem.chem import MolecularService

_SMILES_RE = re.compile(r"\b([A-Za-z0-9@+\-\[\]()=#$%./\\]{4,})\b")
_KEYWORDS = ("smiles", "molecul", "descriptor", "logp", "lipinski", "fingerprint",
             "tanimoto", "similarity", "compound structure")


class MolecularAgent(Agent):
    name = "molecular_analysis"
    description = "Computes molecular descriptors and similarity from SMILES."

    def can_handle(self, query: str) -> float:
        return 0.9 if any(k in query.lower() for k in _KEYWORDS) else 0.1

    def run(self, query: str, ctx: AgentContext) -> AgentResult:
        chem: MolecularService = ctx.chem  # type: ignore[assignment]
        smiles = self._extract_smiles(query, ctx)
        if not smiles:
            return AgentResult(agent=self.name,
                               output="Provide a SMILES string to analyze.", confidence=0.0)
        res, step = self._timed("analyze", lambda: chem.analyze(smiles))
        if not res.available:
            return AgentResult(agent=self.name,
                               output="RDKit not installed (pip install '.[chem]').",
                               confidence=0.0, steps=[step])
        if not res.valid:
            return AgentResult(agent=self.name, output=f"Invalid SMILES: {smiles}",
                               confidence=0.2, steps=[step])
        lip = chem.lipinski_pass(smiles)
        desc = ", ".join(f"{k}={v}" for k, v in res.descriptors.items())
        out = f"Descriptors for {smiles}: {desc}. Lipinski drug-likeness: {'pass' if lip else 'fail'}."
        return AgentResult(agent=self.name, output=out, confidence=0.9, steps=[step],
                           data={"descriptors": res.descriptors, "lipinski": lip})

    @staticmethod
    def _extract_smiles(query: str, ctx: AgentContext) -> str | None:
        payload_smiles = ctx.payload.get("smiles")
        if isinstance(payload_smiles, str) and payload_smiles:
            return payload_smiles
        candidates = _SMILES_RE.findall(query)
        # Heuristic: a SMILES-like token contains ring/bond symbols or mixed case chem atoms.
        for c in candidates:
            if any(ch in c for ch in "()[]=#") or re.search(r"[cnos].*[A-Z]", c):
                return c
        return None
