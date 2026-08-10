from __future__ import annotations

import argparse
import os
from dataclasses import dataclass

DEFAULT_NOMINATIM_URL = "https://nominatim.openstreetmap.org"
NOMINATIM_USER_AGENT = "geotrek-mcp/0.1 (https://github.com/)"


def normalize_geotrek_base_url(url: str) -> str:
    """Turn a GeoTrek instance root URL into its API v2 base URL.

    Accepts either the instance root (https://host) or an already-complete
    API base (https://host/api/v2) and always returns the latter, without a
    trailing slash.
    """
    url = url.strip().rstrip("/")
    if not url:
        raise ValueError("L'URL de l'instance GeoTrek ne peut pas être vide")
    if not url.endswith("/api/v2"):
        url = f"{url}/api/v2"
    return url


@dataclass(frozen=True)
class Config:
    geotrek_base_url: str
    nominatim_url: str
    nominatim_user_agent: str


def load_config(argv: list[str] | None = None) -> Config:
    parser = argparse.ArgumentParser(
        prog="geotrek-mcp",
        description="Serveur MCP pour rechercher des treks sur une instance GeoTrek",
    )
    parser.add_argument(
        "--base-url",
        dest="base_url",
        default=os.environ.get("GEOTREK_BASE_URL"),
        help="URL racine de l'instance GeoTrek (ex: https://geotrek-admin.example.org). "
        "Peut aussi être fournie via la variable d'environnement GEOTREK_BASE_URL.",
    )
    parser.add_argument(
        "--nominatim-url",
        dest="nominatim_url",
        default=os.environ.get("NOMINATIM_URL", DEFAULT_NOMINATIM_URL),
        help="URL de base du service Nominatim utilisé pour le géocodage.",
    )
    args = parser.parse_args(argv)

    if not args.base_url:
        parser.error(
            "L'URL de l'instance GeoTrek est requise : utilisez --base-url "
            "ou la variable d'environnement GEOTREK_BASE_URL."
        )

    return Config(
        geotrek_base_url=normalize_geotrek_base_url(args.base_url),
        nominatim_url=args.nominatim_url.strip().rstrip("/"),
        nominatim_user_agent=NOMINATIM_USER_AGENT,
    )
