"""Domain exceptions."""
from __future__ import annotations


class AgentChemError(Exception):
    """Base error."""


class SecurityError(AgentChemError):
    """Raised on auth, rate-limit, or injection failures."""


class IngestionError(AgentChemError):
    """Raised when a document cannot be parsed."""


class RetrievalError(AgentChemError):
    """Raised when retrieval fails."""
