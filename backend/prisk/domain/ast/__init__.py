"""AST structure extraction domain package with multi-language parser protocol."""

from .extractor import (
    DEFAULT_PARSER_REGISTRY,
    PYTHON_ROLES,
    STRUCTURE_SCHEMA_VERSION,
    extract_changed_structures,
)
from .framework_bases import (
    KNOWN_FRAMEWORK_BASE_MAP,
    NATIVE_FRAMEWORK_BASES,
    SENSITIVE_SETTING_NAMES,
    last_segment,
    resolve_class_bases,
    resolve_framework_base,
)
from .protocol import LanguageParser, ParsedStructure, ParserRegistry, StructureError
from .python_parser import (
    PYTHON_EXTENSIONS,
    PythonAstParser,
    container_kind,
    exception_type_names,
    expr_text,
    literal_facts,
    parse_python_source,
)

__all__ = [
    "DEFAULT_PARSER_REGISTRY",
    "KNOWN_FRAMEWORK_BASE_MAP",
    "NATIVE_FRAMEWORK_BASES",
    "PYTHON_EXTENSIONS",
    "PYTHON_ROLES",
    "SENSITIVE_SETTING_NAMES",
    "STRUCTURE_SCHEMA_VERSION",
    "LanguageParser",
    "ParsedStructure",
    "ParserRegistry",
    "PythonAstParser",
    "StructureError",
    "container_kind",
    "exception_type_names",
    "expr_text",
    "extract_changed_structures",
    "last_segment",
    "literal_facts",
    "parse_python_source",
    "resolve_class_bases",
    "resolve_framework_base",
]
