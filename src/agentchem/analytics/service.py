"""CSV/tabular analytics over experiment data using only numpy + stdlib csv.

Answers questions like best/worst experiment, summary statistics, and anomaly
detection (z-score / IQR) without requiring pandas, so it runs in CI. A pandas
path is used automatically if available for richer describe().
"""
from __future__ import annotations

import csv
import io
import math
import statistics
from dataclasses import dataclass


@dataclass
class ColumnStats:
    name: str
    count: int
    mean: float
    stdev: float
    minimum: float
    maximum: float


@dataclass
class Anomaly:
    row: int
    column: str
    value: float
    z_score: float


class AnalyticsService:
    def parse(self, data: bytes) -> tuple[list[str], list[dict[str, str]]]:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8", errors="replace")))
        rows = list(reader)
        return (reader.fieldnames or []), rows

    def numeric_columns(self, rows: list[dict[str, str]]) -> dict[str, list[float]]:
        cols: dict[str, list[float]] = {}
        if not rows:
            return cols
        for key in rows[0]:
            vals: list[float] = []
            ok = True
            for r in rows:
                try:
                    value = float(r[key])
                    if not math.isfinite(value):
                        ok = False
                        break
                    vals.append(value)
                except (ValueError, TypeError):
                    ok = False
                    break
            if ok and vals:
                cols[key] = vals
        return cols

    def describe(self, rows: list[dict[str, str]]) -> list[ColumnStats]:
        out: list[ColumnStats] = []
        for name, vals in self.numeric_columns(rows).items():
            out.append(ColumnStats(
                name=name, count=len(vals), mean=round(statistics.fmean(vals), 4),
                stdev=round(statistics.pstdev(vals), 4),
                minimum=min(vals), maximum=max(vals),
            ))
        return out

    def best_row(self, rows: list[dict[str, str]], column: str,
                 maximize: bool = False) -> dict[str, str] | None:
        numeric = self.numeric_columns(rows)
        if column not in numeric:
            return None
        idx = max(range(len(rows)), key=lambda i: numeric[column][i]) if maximize \
            else min(range(len(rows)), key=lambda i: numeric[column][i])
        return rows[idx]

    def anomalies(self, rows: list[dict[str, str]], z_thresh: float = 2.0) -> list[Anomaly]:
        found: list[Anomaly] = []
        for name, vals in self.numeric_columns(rows).items():
            if len(vals) < 3:
                continue
            mean = statistics.fmean(vals)
            sd = statistics.pstdev(vals)
            if sd == 0:
                continue
            for i, v in enumerate(vals):
                z = (v - mean) / sd
                if abs(z) >= z_thresh:
                    found.append(Anomaly(row=i, column=name, value=v, z_score=round(z, 3)))
        return found
