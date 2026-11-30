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
        if not rows:
            return AgentResult(agent=self.name, output="The CSV contains no data rows.", confidence=0.0)
        stats, s1 = self._timed("describe", lambda: svc.describe(rows))
        if not stats:
            return AgentResult(agent=self.name, output="No column has a finite number in every row.",
                               confidence=0.0, steps=[s1])
        anomalies, s2 = self._timed("anomalies", lambda: svc.anomalies(rows))

        target = self._infer_column(query, [s.name for s in stats])
        q = query.lower()
        if re.search(r"\b(highest|largest|maximum|max)\b", q):
            maximize = True
        elif re.search(r"\b(lowest|smallest|minimum|min)\b", q):
            maximize = False
        else:
            maximize = any(w in q for w in ("best", "most potent"))
            if target and "ic50" in target.lower():
                maximize = "worst" in q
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
        for col in columns:
            stem = col.split("_", 1)[0]
            if re.search(rf"\b{re.escape(stem)}\b", query, re.I):
                return col
        return columns[0] if columns else None
