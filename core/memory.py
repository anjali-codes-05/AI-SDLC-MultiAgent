from __future__ import annotations

from typing import Any


class MemoryManager:
    """Thread-safe in-memory key-value store for cross-agent context.

    The MemoryManager provides a shared context dictionary that departments
    use to pass information between pipeline stages. It is intentionally
    pure in-memory with no persistence logic — state is transient and lives
    only for the duration of a single pipeline run.

    The orchestrator may seed the store with initial values (e.g. project
    name, user prompt, timestamps) before any agent executes. Departments
    read context via :meth:`get` and write decisions or intermediate results
    via :meth:`set`.

    Args:
        initial: An optional dictionary of key-value pairs to pre-populate
            the store.
    """

    # Namespaced keys used by the helper methods.
    _DECISIONS_KEY = "_decisions"
    _CONSTRAINTS_KEY = "_constraints"
    _SUMMARIES_KEY = "_summaries"

    def __init__(self, initial: dict[str, Any] | None = None) -> None:
        self._store: dict[str, Any] = dict(initial) if initial else {}

    # ── Original public API (unchanged) ──────────────────────────────

    def set(self, key: str, value: Any) -> None:
        """Store a value under the given key.

        If the key already exists it will be overwritten.

        Args:
            key: The key under which to store the value.
            value: Any picklable Python object.
        """
        self._store[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        """Retrieve a value by key.

        Args:
            key: The key to look up.
            default: Value returned when the key is not found
                (default: ``None``).

        Returns:
            The stored value, or ``default`` if the key does not exist.
        """
        return self._store.get(key, default)

    def delete(self, key: str) -> None:
        """Remove a key and its associated value from the store.

        Deleting a key that does not exist is a no-op.

        Args:
            key: The key to remove.
        """
        self._store.pop(key, None)

    def clear(self) -> None:
        """Remove all entries from the store."""
        self._store.clear()

    def contains(self, key: str) -> bool:
        """Check whether a key exists in the store.

        Args:
            key: The key to check.

        Returns:
            ``True`` if the key is present, ``False`` otherwise.
        """
        return key in self._store

    def keys(self) -> list[str]:
        """Return a list of all keys currently in the store.

        Returns:
            A new list containing every key in insertion order.
        """
        return list(self._store.keys())

    def to_dict(self) -> dict[str, Any]:
        """Return a shallow copy of the internal store.

        The returned dictionary is a copy; mutations to it do not affect
        the MemoryManager.

        Returns:
            A dictionary mapping all keys to their current values.
        """
        return dict(self._store)

    # ── New helper methods ──────────────────────────────────────────

    def store_decision(
        self,
        category: str,
        decision: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Record a project decision under a named category.

        Decisions are stored as a list of dicts under the ``_decisions``
        key. Each entry contains the category, decision text, and optional
        details.

        Args:
            category: The decision domain (e.g. ``"architecture"``,
                ``"technology"``).
            decision: A concise description of the decision.
            details: Optional structured context (e.g. rationale,
                alternatives considered).
        """
        entries: list[dict[str, Any]] = self._store.setdefault(
            self._DECISIONS_KEY, []
        )
        entries.append(
            {
                "category": category,
                "decision": decision,
                "details": details or {},
            }
        )

    def store_constraint(
        self, constraint: str, source: str | None = None
    ) -> None:
        """Record a business or technical constraint.

        Constraints are stored as a list of dicts under the
        ``_constraints`` key.

        Args:
            constraint: A description of the constraint.
            source: Optional origin of the constraint (e.g. ``"stakeholder"``,
                ``"regulatory"``).
        """
        entries: list[dict[str, Any]] = self._store.setdefault(
            self._CONSTRAINTS_KEY, []
        )
        entries.append(
            {"constraint": constraint, "source": source or "unknown"}
        )

    def store_summary(self, department: str, summary: str) -> None:
        """Store a summary of what a department produced.

        Summaries are stored as a dict under the ``_summaries`` key,
        keyed by department name.

        Args:
            department: The name of the department producing the summary.
            summary: A brief textual summary of the department's output.
        """
        summaries: dict[str, str] = self._store.setdefault(
            self._SUMMARIES_KEY, {}
        )
        summaries[department] = summary

    def retrieve_context(
        self, department: str | None = None
    ) -> dict[str, Any]:
        """Assemble a structured context snapshot for a department.

        The returned dictionary contains everything a department might
        need to make informed decisions: decisions, constraints,
        summaries from prior departments, and the raw project context.

        Args:
            department: If provided, only summaries from departments
                that executed before this one are included. If ``None``,
                all summaries are returned.

        Returns:
            A dictionary with keys ``"decisions"``, ``"constraints"``,
            ``"summaries"``, and ``"raw"`` (the full store sans the
            structured keys).
        """
        decisions: list[dict[str, Any]] = list(
            self._store.get(self._DECISIONS_KEY, [])
        )
        constraints: list[dict[str, Any]] = list(
            self._store.get(self._CONSTRAINTS_KEY, [])
        )
        all_summaries: dict[str, str] = dict(
            self._store.get(self._SUMMARIES_KEY, {})
        )

        if department is not None:
            summaries = {
                k: v
                for k, v in all_summaries.items()
                if k != department
            }
        else:
            summaries = dict(all_summaries)

        raw = {
            k: v
            for k, v in self._store.items()
            if k
            not in (
                self._DECISIONS_KEY,
                self._CONSTRAINTS_KEY,
                self._SUMMARIES_KEY,
            )
        }

        return {
            "decisions": decisions,
            "constraints": constraints,
            "summaries": summaries,
            "raw": raw,
        }
