from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class GeocodeResult:
    lat: float
    lon: float
    display_name: str


class NominatimClient:
    """Thin wrapper around a Nominatim `/search` endpoint for geocoding place names.

    Respects the Nominatim usage policy by sending a descriptive User-Agent and
    caching results per place name to avoid repeated calls within a session.
    """

    def __init__(self, client: httpx.AsyncClient, base_url: str, user_agent: str):
        self._client = client
        self._base_url = base_url
        self._user_agent = user_agent
        self._cache: dict[str, GeocodeResult | None] = {}

    async def geocode(self, place: str) -> GeocodeResult | None:
        key = place.strip().lower()
        if key in self._cache:
            return self._cache[key]

        params: dict[str, Any] = {"q": place, "format": "json", "limit": 1}
        try:
            resp = await self._client.get(
                f"{self._base_url}/search",
                params=params,
                headers={"User-Agent": self._user_agent},
                timeout=15.0,
            )
        except httpx.HTTPError as exc:
            raise RuntimeError(
                f"Impossible de contacter le service de géocodage Nominatim à {self._base_url} : {exc}"
            ) from exc

        if resp.status_code != 200:
            raise RuntimeError(
                f"Le service Nominatim a répondu avec le statut {resp.status_code} pour la requête '{place}'"
            )

        data = resp.json()
        if not data:
            self._cache[key] = None
            return None

        first = data[0]
        result = GeocodeResult(
            lat=float(first["lat"]),
            lon=float(first["lon"]),
            display_name=first.get("display_name", place),
        )
        self._cache[key] = result
        return result
