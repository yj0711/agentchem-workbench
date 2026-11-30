"""Molecular intelligence via RDKit, with a graceful no-RDKit fallback.

Provides SMILES validation, descriptor computation, Morgan fingerprints, and
Tanimoto similarity. If RDKit isn't installed, methods return a clear
'rdkit-unavailable' status so the rest of the platform still runs.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MolResult:
    smiles: str
    valid: bool
    available: bool = True
    descriptors: dict[str, float] = field(default_factory=dict)
    error: str | None = None


def _rdkit():  # type: ignore[no-untyped-def]
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem, DataStructs, Descriptors

        return Chem, Descriptors, AllChem, DataStructs
    except ImportError:
        return None


class MolecularService:
    def __init__(self) -> None:
        self._rd = _rdkit()

    @property
    def available(self) -> bool:
        return self._rd is not None

    def analyze(self, smiles: str) -> MolResult:
        if self._rd is None:
            return MolResult(smiles=smiles, valid=False, available=False,
                             error="rdkit-unavailable")
        Chem, Descriptors, _, _ = self._rd
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            return MolResult(smiles=smiles, valid=False, error="invalid SMILES")
        return MolResult(
            smiles=smiles,
            valid=True,
            descriptors={
                "mol_weight": round(Descriptors.MolWt(mol), 3),
                "logp": round(Descriptors.MolLogP(mol), 3),
                "h_donors": float(Descriptors.NumHDonors(mol)),
                "h_acceptors": float(Descriptors.NumHAcceptors(mol)),
                "tpsa": round(Descriptors.TPSA(mol), 3),
                "rotatable_bonds": float(Descriptors.NumRotatableBonds(mol)),
            },
        )

    def similarity(self, smiles_a: str, smiles_b: str) -> float | None:
        if self._rd is None:
            return None
        Chem, _, AllChem, DataStructs = self._rd
        ma, mb = Chem.MolFromSmiles(smiles_a), Chem.MolFromSmiles(smiles_b)
        if ma is None or mb is None:
            return None
        fa = AllChem.GetMorganFingerprintAsBitVect(ma, 2, nBits=2048)
        fb = AllChem.GetMorganFingerprintAsBitVect(mb, 2, nBits=2048)
        return round(float(DataStructs.TanimotoSimilarity(fa, fb)), 4)

    def lipinski_pass(self, smiles: str) -> bool | None:
        res = self.analyze(smiles)
        if not res.valid:
            return None
        d = res.descriptors
        violations = sum([
            d["mol_weight"] > 500, d["logp"] > 5,
            d["h_donors"] > 5, d["h_acceptors"] > 10,
        ])
        return violations <= 1
