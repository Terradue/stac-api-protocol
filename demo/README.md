# NAIP GeoParquet demo

A small `StacApiService` implementation using the existing FastAPI adapter.
Collection metadata comes from `collections.json`; item queries use DuckDB and
`pygeofilter-duckdb` over `naip.parquet` from the
[Development Seed sample data](https://github.com/developmentseed/labs-375-stac-geoparquet-backend/tree/main/data).

From the repository root, with Python 3.11 or newer:

```bash
bash demo/download-data.sh
bash demo/start.sh
```

The demo has its own `pyproject.toml`, which registers the service plugin and
declares Uvicorn and database dependencies. `demo/start.sh` creates `demo/.venv`
if needed, installs both the local adapter and demo packages into it, and runs
Uvicorn with that environment's Python. It works from any working directory and
forwards all arguments to Uvicorn, for example `bash demo/start.sh --port 8000`.
Install it in an environment with no other `stacapi.service:item_service` provider.
Set `STAC_DEMO_DATA_DIR` to an absolute directory to use a different data location.
The download script also honors this variable. Downloads are excluded from Git.

In another terminal, with `curl` and `jq` installed:

```bash
bash demo/examples.sh
# Or: bash demo/examples.sh http://127.0.0.1:8090
```

The script makes one request per API operation, including both GET and POST
search, using an actual NAIP tile and spatial/temporal bounds from the dataset.
Swagger documentation is available at `/docs`.

Since version 0.2.0, the protocol supports the
[STAC API - Filter Extension Specification v1.0.0-rc.4](https://github.com/stac-api-extensions/filter/blob/v1.0.0-rc.4/README.md).
The script's GET and POST `/search` examples send CQL2 JSON filters and require a
provider that evaluates them. This demo provider rejects CQL2 filters; its supported
search constraints are listed below. Protocol support does not add filter
evaluation to the demo backend.

All five collection descriptions are exposed. Only NAIP items are loaded;
other listed collections have empty item results. Unknown collections and missing
individual items return 404. Searches support IDs, collections, bbox, intersects,
and inclusive datetime instants/intervals (including open bounds). Results are
sorted by collection and ID, default to 10 items, and have no pagination.
Six-coordinate boxes use XY only because NAIP footprints have no elevation.
The service methods accept the request-derived `base_url`, without a trailing slash, as their first argument
and forward it when delegating to item search. Collection-list navigation links
use this URL, including any deployment prefix, as do the inherited landing-page links.
The original asset and item links are preserved and may point to Planetary Computer.

GET `bbox` accepts comma-separated coordinates or repeated query parameters.
Other GET lists use repeated query parameters, and POST `intersects` is a
JSON-encoded string. `pygeofilter-duckdb` translates the existing search arguments
internally.
Each query uses its own DuckDB connection. Runtime queries use downloaded local
files and a preinstalled spatial extension, with no external database server.

Since v0.4.0, `GeoParquetService.get_queryables(collection_id=None)` loads a fresh
document from `stac_api_demo/queryables.json`. With no collection identifier it
returns catalogue-wide queryables with `$id: /queryables`; with a collection
identifier it sets `$id` to `/collections/{collectionId}/queryables`, URL-encoding
the identifier. Both scopes advertise no CQL2 fields (`properties: {}`,
`additionalProperties: false`) because this demo rejects CQL2 filters. Providers
with CQL2 support can return different fields for each collection. The adapter
checks that the collection exists and preserves the returned document unchanged.
