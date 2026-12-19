"""Tests for the MemoryManager Sprint 8 extensions."""

from __future__ import annotations

from core.memory import MemoryManager


class TestMemoryManagerExtended:
    def test_store_decision(self) -> None:
        mm = MemoryManager()
        mm.store_decision("architecture", "Use microservices", details={"why": "scalability"})
        mm.store_decision("technology", "Use Python")
        ctx = mm.retrieve_context()
        assert len(ctx["decisions"]) == 2
        assert ctx["decisions"][0]["category"] == "architecture"
        assert ctx["decisions"][1]["decision"] == "Use Python"

    def test_store_constraint(self) -> None:
        mm = MemoryManager()
        mm.store_constraint("Must run on ARM", source="stakeholder")
        mm.store_constraint("GDPR compliant")
        ctx = mm.retrieve_context()
        assert len(ctx["constraints"]) == 2
        assert ctx["constraints"][0]["source"] == "stakeholder"
        assert ctx["constraints"][1]["constraint"] == "GDPR compliant"

    def test_store_summary(self) -> None:
        mm = MemoryManager()
        mm.store_summary("planner", "Created execution plan")
        mm.store_summary("product", "Wrote PRD")
        ctx = mm.retrieve_context()
        assert ctx["summaries"]["planner"] == "Created execution plan"
        assert ctx["summaries"]["product"] == "Wrote PRD"

    def test_retrieve_context_excludes_current_department(self) -> None:
        mm = MemoryManager()
        mm.store_summary("planner", "plan")
        mm.store_summary("product", "prd")
        mm.store_summary("engineering", "code")
        ctx = mm.retrieve_context(department="engineering")
        assert "engineering" not in ctx["summaries"]
        assert "planner" in ctx["summaries"]
        assert "product" in ctx["summaries"]

    def test_retrieve_context_with_decisions_and_constraints(self) -> None:
        mm = MemoryManager()
        mm.store_decision("arch", "Use Python")
        mm.store_constraint("Fast", source="user")
        mm.set("project_name", "test")
        ctx = mm.retrieve_context()
        assert len(ctx["decisions"]) == 1
        assert len(ctx["constraints"]) == 1
        assert ctx["raw"]["project_name"] == "test"

    def test_original_api_unchanged(self) -> None:
        mm = MemoryManager(initial={"a": 1})
        mm.set("b", 2)
        assert mm.get("a") == 1
        assert mm.get("b") == 2
        assert mm.get("missing", "x") == "x"
        assert mm.contains("a") is True
        assert mm.keys() == ["a", "b"]
        mm.delete("a")
        assert mm.contains("a") is False
        mm.clear()
        assert mm.keys() == []
