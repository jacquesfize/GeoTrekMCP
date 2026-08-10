# GeoTrek MCP

Serveur MCP (Model Context Protocol) pour rechercher des treks (randonnées, VTT,
équestre, raquette, ...) sur une instance [GeoTrek](https://geotrek.fr/) via son
API publique v2, avec géocodage de lieux via [Nominatim](https://nominatim.org/).

## Outils exposés

- **`search_treks`** — recherche des treks selon la durée (h), le dénivelé
  positif (m), les labels de réglementation, le type d'activité, et la
  proximité d'un lieu (nom, géocodé via Nominatim) ou de coordonnées
  (`lat`/`lon` + `radius_km`).
- **`list_activities`** — liste les types d'activité (pratiques) de
  l'instance GeoTrek, à utiliser dans `search_treks(practice_names=...)`.
- **`list_labels`** — liste les labels de réglementation de l'instance
  GeoTrek, à utiliser dans `search_treks(label_names=...)`.

## Installation

```bash
pip install -e .
```

## Configuration

L'adresse de l'instance GeoTrek est un paramètre du serveur, fourni au
démarrage via variable d'environnement ou argument CLI :

```bash
export GEOTREK_BASE_URL="https://geotrek-admin.ecrins-parcnational.fr"
geotrek-mcp
# ou
geotrek-mcp --base-url https://geotrek-admin.ecrins-parcnational.fr
```

Variables/arguments optionnels :

- `NOMINATIM_URL` / `--nominatim-url` : instance Nominatim à utiliser pour le
  géocodage (défaut : `https://nominatim.openstreetmap.org`).

## Exemple de configuration MCP (Claude Desktop / Claude Code)

```json
{
  "mcpServers": {
    "geotrek": {
      "command": "geotrek-mcp",
      "env": {
        "GEOTREK_BASE_URL": "https://geotrek-admin.ecrins-parcnational.fr"
      }
    }
  }
}
```

## Développement

```bash
pip install -e ".[dev]" 2>/dev/null || pip install -e . pytest
pytest
```

Pour tester interactivement avec l'inspecteur MCP :

```bash
mcp dev geotrek_mcp/server.py
```
