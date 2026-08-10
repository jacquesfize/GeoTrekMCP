from __future__ import annotations

import asyncio
import sys
from dataclasses import dataclass
from typing import Any

import httpx
from mcp.server import MCPServer

from geotrek_mcp.config import Config, load_config
from geotrek_mcp.geotrek_client import GeotrekClient, strip_html
from geotrek_mcp.nominatim_client import NominatimClient

mcp = MCPServer("geotrek")

_TREK_FIELDS = (
    "id,name,description_teaser,duration,ascent,descent,length_2d,"
    "practice,labels,departure,departure_geom,portal,url"
)

_config: Config | None = None
_state_lock = asyncio.Lock()


@dataclass
class _ServerState:
    http_client: httpx.AsyncClient
    geotrek: GeotrekClient
    nominatim: NominatimClient


_state: _ServerState | None = None


async def _get_state() -> _ServerState:
    global _state
    if _state is not None:
        return _state
    async with _state_lock:
        if _state is None:
            if _config is None:
                raise RuntimeError("Le serveur n'a pas été configuré (config manquante)")
            http_client = httpx.AsyncClient()
            _state = _ServerState(
                http_client=http_client,
                geotrek=GeotrekClient(http_client, _config.geotrek_base_url),
                nominatim=NominatimClient(
                    http_client, _config.nominatim_url, _config.nominatim_user_agent
                ),
            )
        return _state


def _resolve_names_to_ids(
    names: list[str] | None, items: list[dict[str, Any]]
) -> tuple[list[int], list[str]]:
    """Resolve user-supplied names to GeoTrek ids (case-insensitive, exact match).

    Returns (matched_ids, unmatched_names).
    """
    if not names:
        return [], []
    by_name = {item["name"].strip().lower(): item["id"] for item in items}
    matched: list[int] = []
    unmatched: list[str] = []
    for name in names:
        item_id = by_name.get(name.strip().lower())
        if item_id is None:
            unmatched.append(name)
        else:
            matched.append(item_id)
    return matched, unmatched


def _build_trek_url(trek: dict[str, Any], portal_by_id: dict[int, str]) -> str | None:
    """Build a user-friendly public trek page URL from the GeoTrek Rando
    portal(s) the trek is published on (`{portal_website}/trek/{id}`), falling
    back to the raw API detail URL if the trek isn't attached to any portal
    with a known website.
    """
    for portal_id in trek.get("portal") or []:
        website = portal_by_id.get(portal_id)
        if website:
            return f"{website.rstrip('/')}/trek/{trek.get('id')}"
    return trek.get("url")


def _format_trek(
    trek: dict[str, Any],
    practice_by_id: dict[int, str],
    label_by_id: dict[int, str],
    portal_by_id: dict[int, str],
) -> dict[str, Any]:
    departure_geom = trek.get("departure_geom")
    departure_coords = None
    if isinstance(departure_geom, (list, tuple)) and len(departure_geom) == 2:
        departure_coords = {"lon": departure_geom[0], "lat": departure_geom[1]}

    length_2d = trek.get("length_2d")
    trek_label_ids = trek.get("labels") or []

    return {
        "id": trek.get("id"),
        "name": trek.get("name"),
        "description_teaser": strip_html(trek.get("description_teaser")),
        "duration_h": trek.get("duration"),
        "ascent_m": trek.get("ascent"),
        "descent_m": trek.get("descent"),
        "length_km": round(length_2d / 1000, 2) if length_2d is not None else None,
        "practice": practice_by_id.get(trek.get("practice")),
        "labels": [label_by_id.get(lid, str(lid)) for lid in trek_label_ids],
        "departure": trek.get("departure"),
        "departure_coords": departure_coords,
        "url": _build_trek_url(trek, portal_by_id),
    }


@mcp.tool()
async def list_activities(force_refresh: bool = False) -> list[dict[str, Any]]:
    """Liste les types d'activité (pratiques) disponibles sur l'instance GeoTrek
    configurée (ex : "A pied", "VTT", "Cheval", "Raquette"...).

    Les noms retournés peuvent être utilisés tels quels dans le paramètre
    `practice_names` de l'outil `search_treks`.
    """
    state = await _get_state()
    practices = await state.geotrek.get_trek_practices(force_refresh=force_refresh)
    ordered = sorted(practices, key=lambda p: p.get("order") or 0)
    return [{"id": p["id"], "name": p["name"]} for p in ordered]


@mcp.tool()
async def list_labels(force_refresh: bool = False) -> list[dict[str, Any]]:
    """Liste les labels de réglementation disponibles sur l'instance GeoTrek
    configurée (ex : "En coeur de parc", "Chiens de protection des troupeaux"...).

    Les noms retournés peuvent être utilisés tels quels dans le paramètre
    `label_names` de l'outil `search_treks`.
    """
    state = await _get_state()
    labels = await state.geotrek.get_labels(force_refresh=force_refresh)
    result = [
        {
            "id": label["id"],
            "name": label["name"],
            "advice": strip_html(label.get("advice"))[:500],
        }
        for label in labels
    ]
    return sorted(result, key=lambda l: l["name"])


@mcp.tool()
async def search_treks(
    duration_min_h: float | None = None,
    duration_max_h: float | None = None,
    ascent_min_m: int | None = None,
    ascent_max_m: int | None = None,
    label_names: list[str] | None = None,
    practice_names: list[str] | None = None,
    place: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
    radius_km: float = 10.0,
    query_text: str | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    """Recherche des treks (randos, VTT, ...) sur l'instance GeoTrek configurée.

    Filtres disponibles : durée en heures (`duration_min_h`/`duration_max_h`),
    dénivelé positif en mètres (`ascent_min_m`/`ascent_max_m`), réglementation
    (`label_names`, noms tels que renvoyés par `list_labels`), type d'activité
    (`practice_names`, noms tels que renvoyés par `list_activities`), et
    proximité géographique soit par nom de lieu (`place`, géocodé via
    Nominatim) soit par coordonnées directes (`lat`/`lon`), combinée à un
    rayon de recherche `radius_km` (défaut 10 km).
    """
    state = await _get_state()

    place_resolved: dict[str, Any] | None = None
    if lat is None or lon is None:
        if place:
            geocoded = await state.nominatim.geocode(place)
            if geocoded is None:
                raise RuntimeError(
                    f"Aucun lieu trouvé pour '{place}' via Nominatim. "
                    "Essayez un nom de lieu plus précis ou fournissez lat/lon directement."
                )
            lat, lon = geocoded.lat, geocoded.lon
            place_resolved = {
                "query": place,
                "display_name": geocoded.display_name,
                "lat": lat,
                "lon": lon,
            }

    practices = await state.geotrek.get_trek_practices()
    labels = await state.geotrek.get_labels()
    portals = await state.geotrek.get_portals()

    practice_ids, unmatched_practices = _resolve_names_to_ids(practice_names, practices)
    label_ids, unmatched_labels = _resolve_names_to_ids(label_names, labels)

    params: dict[str, Any] = {
        "fields": _TREK_FIELDS,
        "duration_min": duration_min_h,
        "duration_max": duration_max_h,
        "ascent_min": ascent_min_m,
        "ascent_max": ascent_max_m,
        "q": query_text,
    }
    if practice_ids:
        params["practices"] = ",".join(str(i) for i in practice_ids)
    if label_ids:
        params["labels"] = ",".join(str(i) for i in label_ids)
    if lat is not None and lon is not None:
        params["point"] = f"{lon},{lat}"
        params["dist"] = int(radius_km * 1000)

    count, treks = await state.geotrek.search_treks(params, limit=limit)

    practice_by_id = {p["id"]: p["name"] for p in practices}
    label_by_id = {l["id"]: l["name"] for l in labels}
    portal_by_id = {p["id"]: p["website"] for p in portals if p.get("website")}
    formatted = [
        _format_trek(trek, practice_by_id, label_by_id, portal_by_id) for trek in treks
    ]

    response: dict[str, Any] = {
        "count_total": count,
        "returned": len(formatted),
        "treks": formatted,
    }
    if place_resolved:
        response["place_resolved"] = place_resolved
    if unmatched_practices:
        response["unmatched_practice_names"] = unmatched_practices
    if unmatched_labels:
        response["unmatched_label_names"] = unmatched_labels
    return response


def main() -> None:
    global _config
    _config = load_config(sys.argv[1:])
    mcp.run(transport=_config.transport, host=_config.host, port=_config.port)


if __name__ == "__main__":
    main()
