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

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from stac_api_demo.service import GeoParquetService

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize(
    ("collection_id", "schema_id"),
    [
        (None, "/queryables"),
        ("naip", "/collections/naip/queryables"),
        ("other collection/id", "/collections/other%20collection%2Fid/queryables"),
    ],
)
def test_demo_queryables_describes_cql2_limitation_and_returns_fresh_document(
    tmp_path: Path,
    collection_id: str | None,
    schema_id: str,
) -> None:
    (tmp_path / "naip.parquet").touch()
    (tmp_path / "collections.json").write_text("[]", encoding="utf-8")
    service = GeoParquetService(tmp_path)

    schema = service.get_queryables(collection_id)
    assert schema["type"] == "object"
    assert schema["properties"] == {}
    assert schema["additionalProperties"] is False
    assert schema["$id"] == schema_id
    schema["properties"] = {"unsupported": {"type": "string"}}
    assert service.get_queryables(collection_id)["properties"] == {}
    assert service.get_queryables()["$id"] == "/queryables"
