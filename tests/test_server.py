from geotrek_mcp.server import _format_trek, _resolve_names_to_ids

PRACTICES = [
    {"id": 2, "name": "VTT", "order": 2},
    {"id": 4, "name": "A pied", "order": 1},
]


def test_resolve_names_to_ids_matches_case_insensitively():
    ids, unmatched = _resolve_names_to_ids(["a pied", "VTT"], PRACTICES)
    assert sorted(ids) == [2, 4]
    assert unmatched == []


def test_resolve_names_to_ids_reports_unmatched_names():
    ids, unmatched = _resolve_names_to_ids(["A pied", "Escalade"], PRACTICES)
    assert ids == [4]
    assert unmatched == ["Escalade"]


def test_resolve_names_to_ids_handles_none():
    assert _resolve_names_to_ids(None, PRACTICES) == ([], [])


def _make_trek(**overrides):
    trek = {
        "id": 995106,
        "name": "10 - Vallon de la Buffe",
        "description_teaser": "Boucle sur piste <b>facile</b>",
        "duration": 2.0,
        "ascent": 433,
        "descent": -435,
        "length_2d": 14393.1,
        "practice": 2,
        "labels": [1, 999],
        "portal": [6, 7],
        "departure": "Le Chazelet",
        "departure_geom": [6.287665960424341, 45.05285159171293],
        "url": "https://example.org/api/v2/trek/995106/",
    }
    trek.update(overrides)
    return trek


PRACTICE_BY_ID = {2: "VTT"}
LABEL_BY_ID = {1: "En coeur de parc"}
PORTAL_BY_ID = {6: "https://www.alpesrando.net", 7: "http://rando-brianconnais.fr"}


def test_format_trek_maps_ids_to_names_and_converts_units():
    formatted = _format_trek(_make_trek(), PRACTICE_BY_ID, LABEL_BY_ID, PORTAL_BY_ID)

    assert formatted["practice"] == "VTT"
    assert formatted["labels"] == ["En coeur de parc", "999"]
    assert formatted["length_km"] == 14.39
    assert formatted["description_teaser"] == "Boucle sur piste facile"
    assert formatted["departure_coords"] == {
        "lon": 6.287665960424341,
        "lat": 45.05285159171293,
    }


def test_format_trek_builds_portal_url_from_first_matching_portal():
    formatted = _format_trek(_make_trek(), PRACTICE_BY_ID, LABEL_BY_ID, PORTAL_BY_ID)

    assert formatted["url"] == "https://www.alpesrando.net/trek/995106"


def test_format_trek_falls_back_to_api_url_without_known_portal():
    trek = _make_trek(portal=[42])

    formatted = _format_trek(trek, PRACTICE_BY_ID, LABEL_BY_ID, PORTAL_BY_ID)

    assert formatted["url"] == "https://example.org/api/v2/trek/995106/"
