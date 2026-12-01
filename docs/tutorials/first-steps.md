<!--
Copyright 2026 Terradue

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Build your first service

This tutorial builds an empty catalogue provider. It demonstrates the six abstract operations of the
service contract and factory discovery without requiring a database. An empty
catalogue cannot demonstrate filtering or item retrieval; replace these methods
with your own application logic when connecting real data.

## 1. Create an adopter package

Create this layout in a separate directory:

```text
my-catalogue/
├── pyproject.toml
└── src/
    └── my_catalogue/
        ├── __init__.py
        ├── provider.py
        └── queryables.json
```

Leave `__init__.py` empty. Put the following in `pyproject.toml`:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "my-catalogue"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["stac-api-protocol>=0.4.0"]

[project.entry-points."stacapi.service"]
item_service = "my_catalogue.provider:create_service"

[tool.hatch.build.targets.wheel]
packages = ["src/my_catalogue"]
```

The entry point belongs to your adopter package. It tells the HTTP adapter where
to find your factory once this package is installed.

## 2. Implement the service port

Put this implementation in `src/my_catalogue/provider.py`:

```python
import json
from importlib.resources import files
from urllib.parse import quote

from geojson import GeometryCollection
from geojson.geometry import Geometry
from pystac import Collection, Item, ItemCollection

from stac_api_protocol.models import Collections
from stac_api_protocol.stac_service import StacApiService


class EmptyCatalogueService(StacApiService):
    """Expose an empty catalogue to demonstrate the service boundary."""

    def get_queryables(self, collection_id: str | None = None) -> dict[str, object]:
        """Return the empty schema with an identifier for the selected scope.

        Args:
            collection_id: Collection to describe, or None for the catalogue.
        """
        schema: dict[str, object] = json.loads(
            files("my_catalogue").joinpath("queryables.json").read_text("utf-8")
        )
        if collection_id is not None:
            schema["$id"] = f"/collections/{quote(collection_id, safe='')}/queryables"
        return schema

    def get_collections(self, base_url: str) -> Collections:
        """Return the catalogue's empty collection listing."""
        return Collections(collections=[], links=[])

    def describe_collection(self, base_url: str, collection_id: str) -> Collection | None:
        """Report that the requested collection does not exist."""
        return None

    def get_features(
        self,
        base_url: str,
        collection_id: str,
        limit: int | None,
        bbox: list[float] | None,
        datetime: str | None,
        filter: str | dict[str, object] | bool | None = None,
    ) -> ItemCollection | None:
        """Report that the requested collection does not exist."""
        return None

    def get_feature(self, base_url: str, collection_id: str, feature_id: str) -> Item | None:
        """Report that the requested item does not exist."""
        return None

    def get_item_search(
        self,
        base_url: str,
        bbox: list[float] | None,
        intersects: Geometry | GeometryCollection | None,
        datetime: str | None,
        limit: int | None,
        ids: list[str] | None,
        collections: list[str] | None,
        filter: str | dict[str, object] | bool | None = None,
    ) -> ItemCollection | None:
        """Return a successful search with no matching items."""
        return ItemCollection([])


def create_service() -> StacApiService:
    """Provide an empty catalogue service to the HTTP adapter."""
    return EmptyCatalogueService(
        id="empty-catalogue", title="Empty catalogue", description="An empty demonstration catalogue"
    )
```

Create `src/my_catalogue/queryables.json` for the provider-owned queryables API,
available since v0.4.0:

```json
{
  "$schema": "https://json-schema.org/draft/2019-09/schema",
  "$id": "/queryables",
  "type": "object",
  "properties": {},
  "additionalProperties": false
}
```

This empty catalogue advertises no queryable fields. Replace the schema with the
fields your backend supports when adding CQL2 evaluation. The global endpoint
calls `get_queryables()`; the collection endpoint passes the collection identifier
after confirming it exists. This example uses the same empty field definitions
with a scope-specific `$id`. A real provider can select a different schema for
each collection. The adapter serves the returned document unchanged.

The class specializes `StacApiService`; the factory returns it through the port.
Neither needs to import FastAPI. All HTTP handling remains in the adapter.

The base class supplies the final landing-page and conformance methods. It builds
links from the incoming landing-page request and advertises the bundled STAC
and OGC conformance classes. Adopters implement the other six abstract operations
and must fulfill those advertised capabilities. This empty example demonstrates
the integration mechanics; it is not a conformance certification.

## 3. Install and serve

From `my-catalogue/`, create an environment and install your package and server:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e . uvicorn
python -m uvicorn stac_api_protocol.main:app --host 127.0.0.1 --port 8000
```

Installation records the entry-point metadata. On application import, the adapter
finds `item_service` in the `stacapi.service` group and loads `create_service`.
FastAPI invokes the provider as a dependency when serving requests.

## 4. Exercise the adapter

In another terminal:

```bash
curl http://127.0.0.1:8000/
curl http://127.0.0.1:8000/collections
curl http://127.0.0.1:8000/search
curl -i http://127.0.0.1:8000/collections/missing
```

Expect a catalogue landing page, an empty collection listing, an empty GeoJSON
FeatureCollection, and an HTTP 404 for the missing collection. You can also try
these requests in `http://127.0.0.1:8000/docs`.

## 5. Connect your application

Replace `EmptyCatalogueService` with your concrete service implementation. Keep
its method signatures compatible with the [service contract](../reference/api.md),
apply the supplied filters in your application, and return the required STAC
objects. Update the factory to construct your configured implementation. The HTTP
adapter and its route definitions do not need to change.
