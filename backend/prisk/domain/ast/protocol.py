"""Language-agnostic AST structure extraction protocol and parser registry."""

from __future__ import annotations

from typing import Any, Protocol, TypedDict, runtime_checkable

from ..ports import SourceAccessError


class ParsedStructure(TypedDict):
    status: str
    path: str
    side: str
    nodes: list[dict[str, Any]]
    error: dict[str, Any] | None


class StructureError(SourceAccessError):
    """Raised when source retrieval or structural parsing fails."""


@runtime_checkable
class LanguageParser(Protocol):
    """Protocol implemented by language-specific structural AST parsers."""

    language: str
    extensions: frozenset[str]

    def supports(self, path: str, role: str) -> bool:
        """Return True when this parser handles ``path`` under the given diff ``role``."""
        ...

    def parse_source(
        self,
        source: str,
        path: str,
        side: str,
        changed_lines: list[int] | None = None,
    ) -> ParsedStructure:
        """Parse raw source text into mapped structural nodes for one diff side."""
        ...

    def diff_structures(
        self,
        base_nodes: list[dict[str, Any]],
        head_nodes: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Compute structural change records between paired base and head node lists."""
        ...


class ParserRegistry:
    """Extensible registry routing changed files to registered LanguageParser implementations."""

    def __init__(self, parsers: list[LanguageParser] | None = None) -> None:
        self._parsers: list[LanguageParser] = []
        self._by_language: dict[str, LanguageParser] = {}
        for parser in parsers or []:
            self.register(parser)

    def register(self, parser: LanguageParser) -> None:
        lang = str(parser.language).strip().lower()
        if not lang:
            raise ValueError("语言解析器必须声明非空 language 标识")
        if lang in self._by_language:
            self._parsers = [p for p in self._parsers if str(p.language).strip().lower() != lang]
        self._by_language[lang] = parser
        self._parsers.append(parser)

    def get(self, language: str) -> LanguageParser | None:
        return self._by_language.get(language.strip().lower())

    def resolve(self, path: str | None, role: str) -> LanguageParser | None:
        if not path:
            return None
        for parser in self._parsers:
            if parser.supports(path, role):
                return parser
        return None

    def supported_languages(self) -> tuple[str, ...]:
        return tuple(self._by_language.keys())

    def supported_extensions(self) -> frozenset[str]:
        exts: set[str] = set()
        for parser in self._parsers:
            exts.update(ext.lower() for ext in parser.extensions)
        return frozenset(exts)
