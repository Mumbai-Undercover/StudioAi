"""
Tests for TF-IDF Ranked Knowledge Search.
"""

from packages.infrastructure.knowledge.indexer import KnowledgeIndexer


def test_knowledge_search_ranked(tmp_path):
    doc1 = tmp_path / "perception.md"
    doc1.write_text(
        "Unreal Engine AIPerceptionComponent is used for enemy perception and line of sight."
    )

    doc2 = tmp_path / "inventory.md"
    doc2.write_text("Inventory system handles items, weapons, ammo, and equipment storage.")

    indexer = KnowledgeIndexer()
    indexer.index_directory(tmp_path, extensions=(".md",))

    results = indexer.search_chunks_ranked("perception line of sight", top_k=2)

    assert len(results) >= 1
    assert results[0].filepath == "perception.md"
    assert results[0].score > 0
