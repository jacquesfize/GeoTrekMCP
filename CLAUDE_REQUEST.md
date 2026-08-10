Je souhaite faire un MCP pour récupérer les randos suivant la description donnée par utilisateur. L'idée est que le MCP utilise l'api d'un instance du logiciel GeoTrek. Tu peux retrouver la description de l'api ici https://geotrek-admin.ecrins-parcnational.fr/api/v2/?format=openapi.

L'idée est d'avoir plusieurs fonctions MCP :
- 1.une pour récupérer les "treks" (peut être une rando, un tracé VTT, etc.) selon : sa durée, le dénivelé, la réglementation (dans les "labels"), sa proximité avec un lieu ou une coordonnées. Les coordonnées du lieu doivent être récupéré par Nominatim.
- 2.une fonction pour récupérer les types d'activités de l'instance GeoTrek (utilisée par la première fonction )
- 3. une fonction pour récupérer les labels (utilisée par la première fonction )

Le paramètre du MCP est l'adresse de l'instance GeoTrek.

Lis la description de l'API et planifie mois le dev de ce MCP