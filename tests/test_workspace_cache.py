"""
Tests for Workspace Hash Cache.
"""

from packages.infrastructure.knowledge.cache import WorkspaceHashCache


def test_workspace_hash_cache(tmp_path):
    cache_file = tmp_path / "cache.json"
    wc = WorkspaceHashCache(cache_file=cache_file)

    test_f = tmp_path / "code.cpp"
    test_f.write_text("void foo() {}", encoding="utf-8")

    assert wc.is_file_modified(test_f, "code.cpp") is True
    wc.save_cache()

    # Second check without file modification should return False
    wc2 = WorkspaceHashCache(cache_file=cache_file)
    assert wc2.is_file_modified(test_f, "code.cpp") is False
