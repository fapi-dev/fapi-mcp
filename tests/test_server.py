"""Smoke tests for the MCP server module."""

import pytest

from fapi_mcp import server


def test_module_exports_main_entry_point():
    assert callable(server.main)


def test_all_expected_tools_are_registered():
    expected = {
        "list_manufacturers",
        "find_article_numbers",
        "find_cross_references",
        "lookup_part",
        "get_part_attributes",
        "find_vehicles_for_part",
        "get_part_image_url",
    }
    registered = {fn.__name__ for fn in [
        server.list_manufacturers,
        server.find_article_numbers,
        server.find_cross_references,
        server.lookup_part,
        server.get_part_attributes,
        server.find_vehicles_for_part,
        server.get_part_image_url,
    ]}
    assert registered == expected


def test_get_client_raises_clear_error_when_key_missing(monkeypatch):
    monkeypatch.delenv("FAPI_API_KEY", raising=False)
    # Reset cached client.
    server._client = None
    with pytest.raises(RuntimeError, match="FAPI_API_KEY"):
        server._get_client()


def test_get_client_caches_singleton(monkeypatch):
    monkeypatch.setenv("FAPI_API_KEY", "test-key")
    server._client = None
    c1 = server._get_client()
    c2 = server._get_client()
    assert c1 is c2
    assert c1.api_key == "test-key"
