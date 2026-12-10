"""Offline drift guards between FastAPI /api/v1 OpenAPI schema and generated frontend TS types."""

from __future__ import annotations

import json
import re
import unittest

from prisk.adapters.api import create_app
from prisk.paths import project_root


class OpenApiContractSyncTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = project_root()
        self.schema_path = self.root / "docs" / "schemas" / "openapi-v1.json"
        self.ts_types_path = self.root / "frontend" / "src" / "types" / "generated" / "openapi.ts"

    def test_checked_in_openapi_matches_live_fastapi_schema(self) -> None:
        self.assertTrue(
            self.schema_path.is_file(),
            f"Missing checked-in OpenAPI contract: {self.schema_path}",
        )
        expected = json.dumps(
            create_app(sample_bundle=None).openapi(),
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ) + "\n"
        actual = self.schema_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertEqual(
            actual,
            expected,
            "docs/schemas/openapi-v1.json drifted from FastAPI create_app().openapi(). "
            "Run backend/scripts/export_openapi.py and npm --prefix frontend run gen:types.",
        )

    def test_generated_frontend_ts_covers_all_openapi_component_schemas(self) -> None:
        self.assertTrue(
            self.ts_types_path.is_file(),
            f"Missing generated frontend OpenAPI types: {self.ts_types_path}",
        )
        spec = json.loads(self.schema_path.read_text(encoding="utf-8"))
        ts_source = self.ts_types_path.read_text(encoding="utf-8")

        schema_names = sorted(spec.get("components", {}).get("schemas", {}).keys())
        self.assertTrue(schema_names, "OpenAPI components.schemas must not be empty")

        missing = [
            name
            for name in schema_names
            if not re.search(rf"\b{re.escape(name)}\s*:", ts_source)
        ]
        self.assertEqual(
            missing,
            [],
            f"frontend/src/types/generated/openapi.ts is missing OpenAPI schemas: {missing}. "
            "Run npm --prefix frontend run gen:types.",
        )


if __name__ == "__main__":
    unittest.main()
