# Copyright 2026 Terradue
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Define catalogue operations and shared landing-page metadata for service providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, final

from pystac import Link

from .models import ConformanceClasses, LandingPage

if TYPE_CHECKING:
    from geojson import GeometryCollection
    from geojson.geometry import Geometry as GeometryGeoJSON
    from pystac import Collection, Item, ItemCollection

    from .models import Collections


class StacApiService(ABC):
    """Provide shared metadata and require adopter-defined catalogue operations.

    The HTTP adapter passes the request base URL as the first argument to
    catalogue operations. It includes any deployment prefix without a trailing
    slash. Providers can use it to construct absolute navigation links.

    Attributes:
        id: Stable catalogue identifier.
        title: Human-readable catalogue title.
        description: Description of the catalogue's contents.
    """

    def __init__(self, id: str, title: str, description: str) -> None:
        """Configure the identity used in the catalogue landing page."""
        self.id = id
        self.title = title
        self.description = description

    @final
    def get_landing_page(self, base_url: str) -> LandingPage:
        """Build metadata and links for the requested catalogue root.

        Args:
            base_url: Absolute catalogue root URL, including any deployment prefix
                without query strings or a trailing slash.
        """
        landing_page = LandingPage(
            id=self.id,
            title=self.title,
            description=self.description,
        )

        landing_page.add_link(Link("self", f"{base_url}/"))
        landing_page.add_link(Link("data", f"{base_url}/collections"))
        landing_page.add_link(Link("conformance", f"{base_url}/conformance"))
        landing_page.add_link(Link("search", f"{base_url}/search"))
        landing_page.add_link(
            Link(
                "http://www.opengis.net/def/rel/ogc/1.0/queryables",
                f"{base_url}/queryables",
                media_type="application/schema+json",
            )
        )

        landing_page.conforms_to = self.get_conformance_declaration().conforms_to
        return landing_page

    @abstractmethod
    def get_collections(self, base_url: str) -> Collections:
        """Return the catalogue's collection listing and navigation links.

        Args:
            base_url: Absolute catalogue root URL supplied by the request, including
                any deployment prefix but no trailing slash. Use it for navigation links.
        """

    @abstractmethod
    def describe_collection(self, base_url: str, collection_id: str) -> Collection | None:
        """Return collection metadata, or None if the collection does not exist.

        Args:
            base_url: Absolute catalogue root URL supplied by the request, including
                any deployment prefix but no trailing slash. Use it for navigation links.
            collection_id: Identifier of the requested collection.
        """

    @abstractmethod
    def get_features(
        self,
        base_url: str,
        collection_id: str,
        limit: int | None,
        bbox: list[float] | None,
        datetime: str | None,
        filter: str | dict[str, object] | bool | None,
    ) -> ItemCollection | None:
        """Return matching items, an empty result, or None for an unavailable resource.

        Args:
            base_url: Absolute catalogue root URL supplied by the request, including
                any deployment prefix but no trailing slash. Use it for navigation links.
            collection_id: Identifier of the collection to search.
            limit: Maximum number of items, or None for the provider default.
            bbox: Spatial bounds, or None to omit spatial filtering.
            datetime: Instant or interval expression, or None to omit time filtering.
            filter: CQL2 expression, or None to omit CQL2 filtering.
        """

    @abstractmethod
    def get_feature(self, base_url: str, collection_id: str, feature_id: str) -> Item | None:
        """Return an item, or None if it does not exist in the collection.

        Args:
            base_url: Absolute catalogue root URL supplied by the request, including
                any deployment prefix but no trailing slash. Use it for navigation links.
            collection_id: Identifier of the containing collection.
            feature_id: Identifier of the requested item.
        """

    @final
    def get_conformance_declaration(self) -> ConformanceClasses:
        """Return a fresh declaration of the advertised STAC and OGC classes.

        Adopter implementations must fulfill these advertised capabilities.
        """
        return ConformanceClasses(
            conforms_to=[
                "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/core",
                "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/oas30",
                "http://www.opengis.net/spec/ogcapi-features-1/1.0/conf/geojson",
                "http://www.opengis.net/spec/ogcapi_common-2/1.0/conf/collections",
                "https://api.stacspec.org/v1.0.0/core",
                "https://api.stacspec.org/v1.0.0/item-search",
                "https://api.stacspec.org/v1.0.0/collections",
                "https://api.stacspec.org/v1.0.0/ogcapi-features",
                "https://api.stacspec.org/v1.0.0/item-search#filter",
                "http://www.opengis.net/spec/ogcapi-features-3/1.0/conf/filter",
                "http://www.opengis.net/spec/ogcapi-features-3/1.0/conf/features-filter",
                "http://www.opengis.net/spec/cql2/1.0/conf/cql2-text",
                "http://www.opengis.net/spec/cql2/1.0/conf/cql2-json",
                "http://www.opengis.net/spec/cql2/1.0/conf/basic-cql2",
                "http://www.opengis.net/spec/cql2/1.0/conf/basic-spatial-functions",
                "http://www.opengis.net/spec/cql2/1.0/conf/advanced-comparison-operators",
            ]
        )

    @abstractmethod
    def get_item_search(
        self,
        base_url: str,
        bbox: list[float] | None,
        intersects: GeometryGeoJSON | GeometryCollection | None,
        datetime: str | None,
        limit: int | None,
        ids: list[str] | None,
        collections: list[str] | None,
        filter: str | dict[str, object] | bool | None,
    ) -> ItemCollection | None:
        """Return matching items, an empty result, or None for an unavailable resource.

        Args:
            base_url: Absolute catalogue root URL supplied by the request, including
                any deployment prefix but no trailing slash. Use it for navigation links.
            bbox: Spatial bounds, or None to omit bounding-box filtering.
            intersects: Geometry to intersect, or None to omit intersection filtering.
            datetime: Instant or interval expression, or None to omit time filtering.
            limit: Maximum number of items, or None for the provider default.
            ids: Item identifiers, or None to search all items.
            collections: Collection identifiers, or None to search all collections.
            filter: CQL2 expression, or None to omit CQL2 filtering.
        """

    @abstractmethod
    def get_queryables(self, collection_id: str | None = None) -> dict[str, object]:
        """Return the JSON Schema describing fields available in CQL2 filters.

        Available since v0.4.0. Providers own the complete JSON-serializable
        document, including its schema dialect, identifier, property definitions,
        and additional-property policy. The adapter returns the document unchanged
        and does not pass a request URL. For collection requests, the adapter
        verifies that the collection exists before calling this method.

        Args:
            collection_id: Collection whose queryable fields to describe, or
                None for catalogue-wide queryables. The global endpoint calls
                this method without arguments.

        Returns:
            A queryables JSON Schema document. Its properties describe searchable
            Item fields, rather than search request parameters such as ``filter``.
        """
