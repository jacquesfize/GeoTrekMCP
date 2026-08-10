from __future__ import annotations

import re
from typing import Any

import httpx

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"[ \t]+")


def strip_html(text: str | None) -> str:
    """Strip HTML markup from GeoTrek rich-text fields (e.g. label advice)."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("<br/>", "\n").replace("<br>", "\n")
    text = _HTML_TAG_RE.sub("", text)
    text = _WHITESPACE_RE.sub(" ", text)
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line).strip()


class GeotrekApiError(RuntimeError):
    """Raised when the GeoTrek API can't be reached or returns an error."""


class GeotrekClient:
    def __init__(self, client: httpx.AsyncClient, base_url: str):
        self._client = client
        self._base_url = base_url
        self._practices_cache: list[dict[str, Any]] | None = None
        self._labels_cache: list[dict[str, Any]] | None = None
        self._portals_cache: list[dict[str, Any]] | None = None

    async def _get(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            resp = await self._client.get(url, params=params, timeout=20.0)
        except httpx.HTTPError as exc:
            raise GeotrekApiError(
                f"Impossible de contacter l'instance GeoTrek à {self._base_url} : {exc}"
            ) from exc
        if resp.status_code != 200:
            raise GeotrekApiError(
                f"L'API GeoTrek a répondu avec le statut {resp.status_code} pour {resp.url} : "
                f"{resp.text[:300]}"
            )
        return resp.json()

    async def _paginate(
        self, path: str, params: dict[str, Any], max_items: int | None = None
    ) -> tuple[int, list[dict[str, Any]]]:
        data = await self._get(f"{self._base_url}{path}", params)
        results: list[dict[str, Any]] = list(data.get("results", []))
        count = data.get("count", len(results))
        next_url = data.get("next")
        while next_url and (max_items is None or len(results) < max_items):
            data = await self._get(next_url)
            results.extend(data.get("results", []))
            next_url = data.get("next")
        if max_items is not None:
            results = results[:max_items]
        return count, results

    async def get_trek_practices(self, force_refresh: bool = False) -> list[dict[str, Any]]:
        if self._practices_cache is None or force_refresh:
            _, self._practices_cache = await self._paginate(
                "/trek_practice/", {"language": "fr", "page_size": 50}
            )
        return self._practices_cache

    async def get_labels(self, force_refresh: bool = False) -> list[dict[str, Any]]:
        if self._labels_cache is None or force_refresh:
            _, self._labels_cache = await self._paginate(
                "/label/", {"language": "fr", "page_size": 50}
            )
        return self._labels_cache

    async def get_portals(self, force_refresh: bool = False) -> list[dict[str, Any]]:
        if self._portals_cache is None or force_refresh:
            _, self._portals_cache = await self._paginate(
                "/portal/", {"language": "fr", "page_size": 50}
            )
        return self._portals_cache

    async def search_treks(
        self, params: dict[str, Any], limit: int
    ) -> tuple[int, list[dict[str, Any]]]:
        query = {k: v for k, v in params.items() if v is not None}
        query.setdefault("language", "fr")
        query["page_size"] = min(max(limit, 1), 50)
        return await self._paginate("/trek/", query, max_items=limit)
