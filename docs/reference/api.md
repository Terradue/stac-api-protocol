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

# Service contract

Adopters subclass `StacApiService`, defined in
`src/stac_api_protocol/stac_service.py`. The HTTP adapter invokes its synchronous
methods with parsed filter values. All eight operations belong to the same
registered `item_service` provider.

The constructor requires `id`, `title`, and `description`. Six catalogue operations
are abstract. `get_landing_page()` and `get_conformance_declaration()` are
final concrete methods and must not be overridden. The landing page uses
root-relative links. Both responses advertise the bundled STAC and OGC
conformance classes, including Filter Extension capabilities since version 0.2.0.

## Operations and routes

| HTTP route | Service method | Return type |
| --- | --- | --- |
| `GET /` | `get_landing_page()` | `LandingPage` |
| `GET /collections` | `get_collections()` | `Collections` |
| `GET /collections/{collectionId}` | `describe_collection(collection_id)` | `pystac.Collection` or `None` |
| `GET /collections/{collectionId}/items` | `get_features(collection_id, limit, bbox, datetime, filter)` | `pystac.ItemCollection` or `None` |
| `GET /collections/{collectionId}/items/{featureId}` | `get_feature(collection_id, feature_id)` | `pystac.Item` or `None` |
| `GET /conformance` | `get_conformance_declaration()` | `ConformanceClasses` |
| `GET /search`, `POST /search` | `get_item_search(bbox, intersects, datetime, limit, ids, collections, filter)` | `pystac.ItemCollection` or `None` |
| `GET /queryables` | `get_queryables()` | JSON Schema (`application/schema+json`) |
| `GET /collections/{collectionId}/queryables` | `get_queryables(collection_id)` after `describe_collection(collection_id)` | JSON Schema (`application/schema+json`) |

`LandingPage`, `Collections`, and `ConformanceClasses` come from
`stac_api_protocol.models`. Use these existing types rather than creating
parallel representations of the HTTP contract.

## Filter Extension support since 0.2.0

**Version 0.2.0 introduced protocol-level support for the
[STAC API - Filter Extension Specification v1.0.0-rc.4](https://github.com/stac-api-extensions/filter/blob/v1.0.0-rc.4/README.md).**

| Request | Filter representation | Default `filter-lang` |
| --- | --- | --- |
| `GET /search` and `GET /collections/{collectionId}/items` | `filter` query parameter containing CQL2 Text or JSON-encoded CQL2 JSON | `cql2-text` |
| `POST /search` | `filter` JSON body field containing a CQL2 JSON expression or a CQL2 Text string | `cql2-json` |

Use `filter-lang` to select `cql2-text` or `cql2-json`. The supported `filter-crs`
is `http://www.opengis.net/def/crs/OGC/1.3/CRS84`. Queryables are exposed at both
catalogue and collection scope, with discovery links in the landing page and
collection metadata. Collection queryables return HTTP 404 for an unknown collection.

The adapter validates CQL2 JSON structure and delegates the expression to the
provider. CQL2 Text is forwarded unchanged. Since 0.2.0, provider implementations
of `get_features` and `get_item_search` must accept a `filter` argument typed as
`str | dict[str, object] | bool | None`: text, a parsed JSON expression, a boolean
predicate, or no filter. These argument types require no Pydantic import.

Providers are responsible for evaluating expressions, combining them with other
search constraints, and fulfilling the advertised conformance classes. Protocol
support and protocol tests do not certify a backend's filtering behavior.

## Provider-defined queryables since v0.4.0

**Version 0.4.0 adds the abstract `get_queryables(collection_id: str | None = None) -> dict[str, object]` method.**
Existing providers must implement this method before they can be instantiated.
The adapter no longer loads the protocol's bundled `queryables.json`.

Return a JSON-serializable JSON Schema document describing the Item fields your
backend supports in CQL2 expressions. Providers own `$schema`, `$id`, `type`,
`properties`, and `additionalProperties`. Keep the schema in your provider
package and load it with `importlib.resources`, as the demo does. Queryable names
are Item fields such as `id` or `eo:cloud_cover`; request parameters such as
`filter` and `filter-lang` are not queryable fields.

Both `/queryables` and `/collections/{collectionId}/queryables` return the provider's
document unchanged with media type `application/schema+json`. The global endpoint
calls `get_queryables()` with the default `collection_id=None` for catalogue-wide
queryables. The collection endpoint passes its collection identifier to
`get_queryables(collection_id)`, allowing the provider to return different fields,
constraints, and metadata for each collection. No request URL is passed.
The adapter does not rewrite `$id` or validate the returned schema. Configure
the document's identifier for each scope in the provider.
For collection requests, the adapter first checks that the collection exists;
unknown collections return HTTP 404 without calling `get_queryables()`. A provider
failure returns HTTP 500 with a generic description.

The demo implements the method using its own packaged JSON file. Because its
backend rejects CQL2 expressions, it returns empty `properties` and
`additionalProperties: false` in both scopes. It sets `$id` to `/queryables` for
the catalogue or `/collections/{collectionId}/queryables` for a collection,
URL-encoding the collection identifier. This documents the demo's limitation; it does not
make the demo fulfill the protocol's advertised CQL2 conformance classes.

## Filter and result semantics

- `bbox` is a list of numbers or `None`; `ids` and `collections` are lists of strings
  or `None`.
- `datetime` is a string or `None`. The adapter validates timezone-qualified
  RFC 3339 instants and intervals before delegation. Open interval bounds use
  `..`; both bounds cannot be open, and closed bounds must be ordered.
- `intersects` reaches the service as a GeoJSON geometry or geometry collection,
  or `None`. In the current implementation, both the GET parameter and the POST
  `SearchBody.intersects` field accept a **JSON-encoded string**. The adapter parses
  that string before invoking the service.
- The default `limit` is 10; HTTP validation constrains supplied numeric limits
  to 1–10000. The service signature also permits `None`.
- Applying filters, choosing items, and constructing result links are the
  adopter's responsibility. Passing validation does not execute a search.
- Return `ItemCollection([])` for a successful search with no matches. Returning
  `None` from an item-list or search operation causes an HTTP 404 response.
- Return `None` for a missing collection or individual item. The adapter maps it
  to HTTP 404.
- The base class sets `LandingPage.conforms_to` from its conformance declaration.
  Its serializer adds `conformsTo` to the catalogue JSON. `ConformanceClasses` exposes `conforms_to` in Python and
  the `conformsTo` alias in JSON.
- `Collections` wraps PySTAC collections and links and serializes them to JSON.

The landing-page contract requires a `LandingPage`, although the route also maps
an absent result to HTTP 404. Collection-list and conformance methods must return
their declared models.

## Errors

Malformed datetime filters produce HTTP 400. Invalid geometry strings and request
validation failures produce HTTP 422. Service exceptions caught by the route
handlers become HTTP 500; their current descriptions include the exception text.
Avoid putting sensitive data in exceptions that cross this boundary. Unhandled
application exceptions are logged and receive a generic HTTP 500 response.

HTTP error bodies use the package's STAC exception model with `code` and
`description` fields. Service implementations should express normal missing
resources through the optional return values above; they do not need to construct
FastAPI responses or raise FastAPI exceptions.

## Python service base class

::: stac_api_protocol.stac_service.StacApiService

## Provider discovery

::: stac_api_protocol.plugin_loader.load_dependency

See [Register a service factory](../how-to/register-service.md) for packaging
metadata and startup diagnostics.
