"""
Tests for Persistent Project Memory Store.
"""

from packages.infrastructure.memory.store import ProjectMemoryStore


def test_memory_store_record_and_query(tmp_path):
    db_file = tmp_path / "memory.db"
    store = ProjectMemoryStore(db_path=db_file)

    store.record_decision(
        "PoliceAI", "PerceptionSystem", "Use AIPerceptionComponent", category="Architecture"
    )

    results = store.query_decisions(feature_name="PoliceAI")
    assert len(results) == 1
    assert results[0]["key"] == "PerceptionSystem"
    assert results[0]["value"] == "Use AIPerceptionComponent"
