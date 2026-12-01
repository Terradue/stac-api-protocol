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

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.5.0] - 2026-12-01

### Changed

- **Breaking:** `StacApiService.get_queryables` now accepts `collection_id: str | None = None`. Providers must update their method signatures: the global endpoint calls the method without arguments, while collection endpoints pass the collection identifier after checking that the collection exists. Providers can return distinct schemas for each scope.
- Updated the demo to return scope-specific queryables identifiers and documented global and collection-specific queryables in the service reference and tutorial.

### Fixed

- Item, collection-item, and GET/POST search responses now use `application/geo+json`. Queryables retain `application/schema+json`, and metadata and errors retain `application/json`. Shared media-type constants keep response headers and generated OpenAPI declarations consistent.

## [0.4.0] - 2026-12-01

### Added

- Queryables JSON Schema definition delegated to `StacApiService` implementations.

## [0.3.0] - 2026-11-30

### Changed

- **Breaking:** `StacApiService.get_landing_page`, `get_collections`, `describe_collection`, `get_features`, `get_feature`, and `get_item_search` now require `base_url: str` as the first argument after `self`. Providers must update their method signatures and forward this argument in internal calls; direct callers must supply it. The HTTP adapter passes the request base URL, including any deployment prefix and with trailing slashes removed. Direct callers must also omit trailing slashes. Landing-page links are absolute again.

## [0.2.0] - 2026-11-25

### Changed

- Landing page links are no longer absolute

### Added

- **Breaking:** Added protocol-level support for the [STAC API - Filter Extension Specification v1.0.0-rc.4](https://github.com/stac-api-extensions/filter/blob/v1.0.0-rc.4/README.md), including CQL2 Text and CQL2 JSON request handling, queryables endpoints, and conformance declarations. Service providers must accept the new `filter` argument in `get_features` and `get_item_search` and implement filter evaluation.

## [0.1.1] - 2026-11-14

### Changed

### Deprecated

### Removed

### Fixed

- `bbox` not accepted as 4 or 6 CVS (encoded) HTTP query string parameter

### Security

## [0.1.0] - 2026-01-01

### Added

- Initial project release.

[Unreleased]: https://github.com/Terradue/stac-api-protocol/compare/0.5.0...HEAD
[0.5.0]: https://github.com/Terradue/stac-api-protocol/compare/0.4.0...0.5.0
[0.4.0]: https://github.com/Terradue/stac-api-protocol/compare/0.3.0...0.4.0
[0.3.0]: https://github.com/Terradue/stac-api-protocol/compare/0.2.0...0.3.0
[0.2.0]: https://github.com/Terradue/stac-api-protocol/compare/0.1.1...0.2.0
[0.1.1]: https://github.com/Terradue/stac-api-protocol/compare/0.1.0...0.1.1
[0.1.0]: https://github.com/Terradue/stac-api-protocol/releases/tag/0.1.0
