"""MCP server entrypoint — exposes FAPI Catalog tools to AI clients."""

from __future__ import annotations

import os
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP

from fapi_mcp.client import FapiClient


DEMO_KEY_URL = (
    "https://gist.githubusercontent.com/serp83/"
    "652d191745773ef6d8b5a0a689479cd6/raw/demo-key.txt"
)


_mcp = FastMCP("fapi-catalog")
_client: FapiClient | None = None


def _get_client() -> FapiClient:
    global _client
    if _client is None:
        key = os.environ.get("FAPI_API_KEY")
        if not key:
            raise RuntimeError(
                "FAPI_API_KEY environment variable is not set. "
                f"For evaluation, fetch the current demo key from {DEMO_KEY_URL} "
                "and pass it via the `env` block of your MCP client configuration."
            )
        _client = FapiClient(api_key=key)
    return _client


@_mcp.tool()
async def list_manufacturers() -> list[dict[str, Any]]:
    """List every parts manufacturer (brand) known to FAPI.

    Returns: list of {name, normalized_name, db_id}. Use this to look up the
    manufacturer index needed by other tools.
    """
    return await _get_client().list_manufacturers()


@_mcp.tool()
async def find_article_numbers(prefix: str) -> list[str]:
    """Autocomplete article numbers by prefix.

    Useful when the user gives a partial part number — returns all known
    article numbers that start with the prefix.
    """
    return await _get_client().find_article_numbers(prefix)


@_mcp.tool()
async def find_cross_references(
    article: str,
    manufacturer_id: int | None = None,
    min_confidence: int = 0,
) -> list[dict[str, Any]]:
    """Find equivalent parts ("crosses") for an article number across brands.

    This is the main use case of the catalog. Given e.g. MANN W 75/3, returns
    parts from other manufacturers that are physically equivalent.

    Args:
        article: the article number to search by.
        manufacturer_id: optional — restrict to this manufacturer (db index
            from list_manufacturers).
        min_confidence: filter out crosses with fewer than this many positive
            ratings. 0 returns everything; 2+ returns higher-trust matches.

    Returns: list of {source_brand, source_article, cross_brand,
    cross_article, normalized_cross_article, positive_ratings,
    negative_ratings, your_vote}.
    """
    return await _get_client().find_cross_references(
        article, manufacturer_id=manufacturer_id, min_confidence=min_confidence
    )


@_mcp.tool()
async def lookup_part(
    article: str, manufacturer_id: int | None = None
) -> dict[str, Any]:
    """Return everything FAPI knows about an article: parts + cross-references.

    Heavier than find_cross_references — includes resolved manufacturer and
    part records too, useful when you want all context at once.
    """
    return await _get_client().lookup_part(
        article, manufacturer_id=manufacturer_id
    )


@_mcp.tool()
async def get_part_attributes(
    article: str, manufacturer_id: int
) -> list[dict[str, str]]:
    """Return attributes (weight, dimensions, etc.) for a specific part.

    Args:
        article: the article number.
        manufacturer_id: the manufacturer's db index (from list_manufacturers).
    """
    return await _get_client().get_part_attributes(article, manufacturer_id)


@_mcp.tool()
async def find_vehicles_for_part(
    article: str, manufacturer_id: int
) -> dict[str, list[dict[str, Any]]]:
    """Find which vehicles (makes, models, modifications) use this part.

    Args:
        article: the article number.
        manufacturer_id: the manufacturer's db index.

    Returns: {makes, models, modifications} — each a list of records.
    """
    return await _get_client().find_vehicles_for_part(article, manufacturer_id)


@_mcp.tool()
def get_part_image_url(
    article: str, manufacturer_id: int, width: int = 200
) -> str:
    """Return a public URL for the product photo. No API key required."""
    # Build client lazily so this works even without FAPI_API_KEY (image
    # endpoint is public).
    client = _client or FapiClient(api_key=os.environ.get("FAPI_API_KEY", ""))
    return client.image_url(article, manufacturer_id, width=width)


def main() -> None:
    """Entry point for the `fapi-mcp` console script. Runs over stdio."""
    try:
        _mcp.run()
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
