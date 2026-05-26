"""Async HTTP client for the FAPI Catalog API.

Wraps the raw API and produces normalized records:
- Resolves manufacturer indices in /analogList responses to brand names.
- Strips API-internal field abbreviations (mfi, ns, dbi, ...) in favor of
  descriptive keys.
- Translates HTTP errors to typed exceptions.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

import httpx


DEFAULT_BASE_URL = "https://fapi.iisis.ru/fapi/v2"
DEFAULT_STATIC_URL = "https://static.fapi.iisis.ru/fapi/v2"


class FapiError(Exception):
    """Base for all FAPI client errors."""


class FapiAuthError(FapiError):
    """401: API key invalid or missing."""


class FapiBlockedError(FapiError):
    """403: API key blocked due to abuse or terms violation."""


class FapiBadRequestError(FapiError):
    """400: invalid request parameters."""


class FapiClient:
    def __init__(
        self,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        static_url: str = DEFAULT_STATIC_URL,
        timeout: float = 30.0,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.static_url = static_url.rstrip("/")
        self._client = httpx.AsyncClient(timeout=timeout)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "FapiClient":
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.aclose()

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        full_params = {"ui": self.api_key, **(params or {})}
        url = f"{self.base_url}{path}"
        r = await self._client.get(url, params=full_params)
        if r.status_code == 401:
            raise FapiAuthError(f"Authentication failed for {path}: {r.text[:200]}")
        if r.status_code == 403:
            raise FapiBlockedError(f"API key blocked: {r.text[:200]}")
        if r.status_code == 400:
            raise FapiBadRequestError(f"Bad request for {path}: {r.text[:200]}")
        r.raise_for_status()
        return r.json()

    async def list_manufacturers(self) -> list[dict[str, Any]]:
        """Return all manufacturers (brands) known to FAPI."""
        data = await self._get("/manufacturerList")
        return [
            {
                "name": row["ds"],
                "normalized_name": row["da"],
                "db_id": row["dbi"],
            }
            for row in data.get("mf", [])
        ]

    async def find_article_numbers(self, prefix: str) -> list[str]:
        """Autocomplete article numbers by prefix."""
        return await self._get("/productNumberList", {"n": prefix})

    async def find_cross_references(
        self,
        article: str,
        manufacturer_id: int | None = None,
        min_confidence: int = 0,
    ) -> list[dict[str, Any]]:
        """Find cross-reference (equivalent) parts for an article.

        Returns a flat list, each entry joining the analog record with the
        resolved source/cross brand and article (from the composite response).
        Apply ``min_confidence`` (>=0) to drop low-rated crosses.
        """
        composite = await self._fetch_analog_composite(article, manufacturer_id)
        return self._denormalize_crosses(composite, min_confidence=min_confidence)

    async def lookup_part(
        self,
        article: str,
        manufacturer_id: int | None = None,
    ) -> dict[str, Any]:
        """Return everything FAPI knows about an article (parts + crosses)."""
        composite = await self._fetch_analog_composite(article, manufacturer_id)
        return {
            "manufacturers": [
                {"name": m["ds"], "normalized_name": m["da"], "db_id": m["dbi"]}
                for m in composite.get("manufacturerList", {}).get("mf", [])
            ],
            "parts": [
                {
                    "brand_index": p["mfi"],
                    "article": p["n"],
                    "normalized_article": p["ns"],
                    "description": p["d"],
                    "aggregate_rating": p.get("sr"),
                    "db_id": p["dbi"],
                    "last_updated_ms": p.get("upd"),
                }
                for p in composite.get("productList", {}).get("p", [])
            ],
            "crosses": self._denormalize_crosses(composite, min_confidence=0),
        }

    async def _fetch_analog_composite(
        self, article: str, manufacturer_id: int | None
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"n": article}
        if manufacturer_id is not None:
            params["mfi"] = manufacturer_id
        return await self._get("/analogList", params)

    @staticmethod
    def _denormalize_crosses(
        composite: dict[str, Any], *, min_confidence: int
    ) -> list[dict[str, Any]]:
        mfs = {m["i"]: m for m in composite.get("manufacturerList", {}).get("mf", [])}
        parts = {p["i"]: p for p in composite.get("productList", {}).get("p", [])}
        out = []
        for a in composite.get("analogList", {}).get("a", []):
            if a.get("rp", 0) < min_confidence:
                continue
            source_part = parts.get(a["pi"], {})
            cross_part = parts.get(a["pai"], {})
            source_brand = mfs.get(a["mfi"], {})
            cross_brand = mfs.get(a["mfai"], {})
            out.append(
                {
                    "source_brand": source_brand.get("ds"),
                    "source_article": source_part.get("n") or a.get("ns"),
                    "cross_brand": cross_brand.get("ds"),
                    "cross_article": cross_part.get("n") or a.get("nsa"),
                    "normalized_cross_article": a.get("nsa"),
                    "positive_ratings": a.get("rp", 0),
                    "negative_ratings": a.get("rm", 0),
                    "your_vote": a.get("_int", -1),
                }
            )
        return out

    async def get_part_attributes(
        self, article: str, manufacturer_id: int
    ) -> list[dict[str, str]]:
        """Return list of attribute key/value pairs (weight, dimensions, ...)."""
        data = await self._get(
            "/productParameterList", {"n": article, "mfi": manufacturer_id}
        )
        return list(data.get("p", []))

    async def find_vehicles_for_part(
        self, article: str, manufacturer_id: int
    ) -> dict[str, list[dict[str, Any]]]:
        """Return the makes / models / modifications that use this part."""
        data = await self._get(
            "/productApplicabilityList", {"mfi": manufacturer_id, "n": article}
        )
        return {
            "makes": [
                {"name": m["ds"], "normalized_name": m["da"], "db_id": m["dbi"]}
                for m in data.get("manufacturerList", {}).get("mf", [])
            ],
            "models": [
                {"name": m["d"], "make_index": m["mfi"], "index": m["i"]}
                for m in data.get("modelList", {}).get("m", [])
            ],
            "modifications": [
                {
                    "name": m["d"],
                    "model_index": m["mdi"],
                    "make_index": m["mfi"],
                    "index": m["i"],
                    "construction_begin_ms": m.get("cb"),
                }
                for m in data.get("modificationList", {}).get("m", [])
            ],
        }

    def image_url(
        self, article: str, manufacturer_id: int, width: int = 200
    ) -> str:
        """Return URL to the product image (no HTTP call performed).

        Image endpoint is public — no API key required.
        """
        qs = urlencode({"mfi": manufacturer_id, "n": article, "width": width})
        return f"{self.static_url}/imageList?{qs}"
