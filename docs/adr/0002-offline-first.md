# ADR 0002: Offline-first embeddings and LLM

## Status: accepted

## Context
A portfolio project must be trivially runnable by a reviewer and must pass CI
without secrets or large model downloads.

## Decision
Default to a deterministic hashing embedder and a grounded extractive mock LLM;
make OpenAI-compatible providers a one-env-var swap.

## Rationale
Reproducible tests, zero-cost demos, and no key management, while still proving
the real retrieval/ranking/citation/agent machinery. Production simply sets
`AGENTCHEM_LLM_PROVIDER=openai` and `AGENTCHEM_EMBED_PROVIDER=openai`.

## Consequences
The mock LLM is extractive, not generative; its answers are stitched from
context. That is the correct trade-off for demonstrating *engineering* rather
than model quality.
