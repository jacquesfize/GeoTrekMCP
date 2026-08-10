import pytest

from geotrek_mcp.config import normalize_geotrek_base_url


def test_normalize_root_url_appends_api_v2():
    assert (
        normalize_geotrek_base_url("https://geotrek-admin.example.org")
        == "https://geotrek-admin.example.org/api/v2"
    )


def test_normalize_strips_trailing_slash():
    assert (
        normalize_geotrek_base_url("https://geotrek-admin.example.org/")
        == "https://geotrek-admin.example.org/api/v2"
    )


def test_normalize_is_idempotent_when_api_v2_already_present():
    assert (
        normalize_geotrek_base_url("https://geotrek-admin.example.org/api/v2")
        == "https://geotrek-admin.example.org/api/v2"
    )
    assert (
        normalize_geotrek_base_url("https://geotrek-admin.example.org/api/v2/")
        == "https://geotrek-admin.example.org/api/v2"
    )


def test_normalize_rejects_empty_url():
    with pytest.raises(ValueError):
        normalize_geotrek_base_url("   ")
