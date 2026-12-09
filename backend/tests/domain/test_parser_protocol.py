"""Unit tests verifying the multi-language LanguageParser protocol and ParserRegistry."""

from __future__ import annotations

import unittest
from typing import Any

from prisk.domain.ast import (
    DEFAULT_PARSER_REGISTRY,
    STRUCTURE_SCHEMA_VERSION,
    LanguageParser,
    ParsedStructure,
    ParserRegistry,
    PythonAstParser,
    extract_changed_structures,
)


class _StubTypeScriptParser:
    language: str = "typescript"
    extensions: frozenset[str] = frozenset({".ts", ".tsx"})

    def supports(self, path: str, role: str) -> bool:
        return role in {"business", "test"} and path.lower().endswith((".ts", ".tsx"))

    def parse_source(
        self,
        source: str,
        path: str,
        side: str,
        changed_lines: list[int] | None = None,
    ) -> ParsedStructure:
        return {
            "status": "ok",
            "path": path,
            "side": side,
            "nodes": [
                {
                    "node_id": f"{side}:ts:export_fn",
                    "side": side,
                    "kind": "function",
                    "name": "export_fn",
                    "qualified_name": "export_fn",
                    "match_key": "function:export_fn",
                    "start_line": 1,
                    "end_line": max(1, len(source.splitlines())),
                    "changed_lines": list(changed_lines or []),
                    "fingerprint": str(len(source)),
                    "details": {"signature": "export_fn()"},
                }
            ],
            "error": None,
        }

    def diff_structures(
        self,
        base_nodes: list[dict[str, Any]],
        head_nodes: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        if not base_nodes and head_nodes:
            return [{"change_type": "node_added", "kind": "function", "node_id": head_nodes[0]["node_id"]}]
        return []


class ParserProtocolTests(unittest.TestCase):
    def test_python_parser_conforms_to_protocol_and_default_registry(self) -> None:
        parser = PythonAstParser()
        self.assertIsInstance(parser, LanguageParser)
        self.assertEqual(DEFAULT_PARSER_REGISTRY.supported_languages(), ("python",))
        self.assertIn(".py", DEFAULT_PARSER_REGISTRY.supported_extensions())
        self.assertIsInstance(DEFAULT_PARSER_REGISTRY.resolve("app/views.py", "business"), PythonAstParser)
        self.assertIsNone(DEFAULT_PARSER_REGISTRY.resolve("README.md", "other"))
        self.assertIsNone(DEFAULT_PARSER_REGISTRY.resolve("app/script.js", "business"))

    def test_custom_language_parser_plugs_into_extract_changed_structures(self) -> None:
        stub = _StubTypeScriptParser()
        self.assertIsInstance(stub, LanguageParser)
        registry = ParserRegistry([PythonAstParser(), stub])
        self.assertEqual(set(registry.supported_languages()), {"python", "typescript"})
        self.assertTrue({".py", ".ts", ".tsx"} <= registry.supported_extensions())

        diff_record = {
            "schema_version": "prisk.diff.v2",
            "status": "ok",
            "repo": "example/web",
            "pr_number": 7,
            "base_sha": "a" * 40,
            "head_sha": "b" * 40,
            "files": [
                {
                    "old_path": None,
                    "new_path": "src/api.ts",
                    "status": "added",
                    "role": "business",
                    "is_python": False,
                    "additions": 2,
                    "deletions": 0,
                    "binary": False,
                    "hunks": [
                        {
                            "old_start": 0,
                            "old_count": 0,
                            "new_start": 1,
                            "new_count": 2,
                            "lines": [
                                {"kind": "add", "old_line": None, "new_line": 1, "text": "export function export_fn() {"},
                                {"kind": "add", "old_line": None, "new_line": 2, "text": "  return 1; }"},
                            ],
                        }
                    ],
                }
            ],
        }
        sources = {("b" * 40, "src/api.ts"): "export function export_fn() {\n  return 1;\n}\n"}
        result = extract_changed_structures(
            diff_record,
            source_loader=lambda sha, path: sources[(sha, path)],
            parser_registry=registry,
        )
        self.assertEqual(result["schema_version"], STRUCTURE_SCHEMA_VERSION)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["summary"]["files_attempted"], 1)
        self.assertEqual(result["summary"]["files_parsed"], 1)
        self.assertEqual(result["files"][0]["language"], "typescript")
        self.assertEqual(result["files"][0]["structural_changes"][0]["change_type"], "node_added")


if __name__ == "__main__":
    unittest.main()
