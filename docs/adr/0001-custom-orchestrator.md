# ADR 0001: Custom typed orchestrator instead of LangGraph

## Status: accepted

## Context
The platform routes a query to one of several specialized agents. LangGraph /
LangChain are the obvious off-the-shelf choice.

## Decision
Implement a ~120-LOC typed orchestration layer (`Agent` protocol, `Coordinator`,
`Orchestrator`) instead.

## Rationale
- **Reviewability:** a reviewer can read the entire routing logic in one sitting;
  it demonstrates understanding rather than glue.
- **Determinism:** routing is a transparent scoring function, so behavior is
  explainable — valuable in a scientific setting.
- **Stability:** avoids LangChain's rapid API churn and heavy transitive deps.

## Consequences
We forgo LangGraph's graph visualization and prebuilt tool integrations. The
`Agent` interface is intentionally small, so adopting LangGraph later (or adding
multi-hop plans) is a contained change.
