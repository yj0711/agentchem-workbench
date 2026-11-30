"""Analyzes tabular experiment data: best result, stats, anomalies."""
from __future__ import annotations

import re

from agentchem.agents.base import Agent, AgentContext, AgentResult
from agentchem.analytics import AnalyticsService

_KEYWORDS = ("experiment", "csv", "anomal", "best", "worst", "statistic",
             "mean", "average", "ic50", "compare", "dataset")


class CSVAnalyticsAgent(Agent):
    name = "csv_analytics"
    description = "Runs statistics and anomaly detection over uploaded tabular data."

    def can_handle(self, query: str) -> float:
        q = query.lower()
        return 0.9 if any(k in q for k in _KEYWORDS) else 0.1

    def run(self, query: str, ctx: AgentContext) -> AgentResult:
        svc: AnalyticsService = ctx.analytics  # type: ignore[assignment]
        data = ctx.payload.get("csv_bytes")
        if not isinstance(data, bytes):
            return AgentResult(agent=self.name, output="No CSV data provided.", confidence=0.0)
        _, rows = svc.parse(data)
        stats, s1 = self._timed("describe", lambda: svc.describe(rows))
        anomalies, s2 = self._timed("anomalies", lambda: svc.anomalies(rows))

        target = self._infer_column(query, [s.name for s in stats])
        maximize = any(w in query.lower() for w in ("best", "highest", "max", "most potent"))
        # For potency (IC50) lower is better; flip if the metric looks like IC50.
        if target and "ic50" in target.lower():
            maximize = not maximize
        best = svc.best_row(rows, target, maximize=maximize) if target else None

        lines = [f"Analyzed {len(rows)} rows across {len(stats)} numeric columns."]
        if best and target:
            lines.append(f"Best by '{target}': {best}")
        if anomalies:
            lines.append(f"Detected {len(anomalies)} anomalies "
                         f"(e.g. row {anomalies[0].row}, {anomalies[0].column}={anomalies[0].value}, "
                         f"z={anomalies[0].z_score}).")
        for s in stats:
            lines.append(f"  {s.name}: mean={s.mean}, std={s.stdev}, "
                         f"min={s.minimum}, max={s.maximum}")
        return AgentResult(
            agent=self.name, output="\n".join(lines), confidence=0.85, steps=[s1, s2],
            data={"stats": [s.__dict__ for s in stats],
                  "anomalies": [a.__dict__ for a in anomalies]},
        )

    @staticmethod
    def _infer_column(query: str, columns: list[str]) -> str | None:
        for col in columns:
            if re.search(re.escape(col), query, re.I):
                return col
        return columns[0] if columns else None
