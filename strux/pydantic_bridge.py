"""
Enterprise Pydantic Bridge for Strux.
Enables bidirectional conversion between typed Pydantic models and Strux documents,
providing a drop-in, token-efficient replacement for JSON Mode in AI Agent workflows.
"""

from typing import Type, TypeVar, Any, Dict, List
from .parser import parse
from .serializers import ast_to_strux, render_inline

T = TypeVar("T")

def to_pydantic(ast_or_text: Any, model_class: Type[T]) -> T:
    """
    Extracts structured fields from a Strux document or AST into a typed Pydantic instance.
    """
    try:
        from pydantic import BaseModel
    except ImportError:
        raise ImportError("Pydantic is required to use 'to_pydantic'. Please install pydantic via 'pip install pydantic'.")

    if isinstance(ast_or_text, str):
        ast = parse(ast_or_text)
    elif isinstance(ast_or_text, dict):
        ast = ast_or_text
    else:
        raise TypeError("ast_or_text must be a Strux string or AST dict")

    extracted_data: Dict[str, Any] = {}
    blocks = ast.get("blocks", [])

    # Extract all document-level meta
    for b in blocks:
        if b.get("kind") == "meta":
            key = b.get("attributes", {}).get("key")
            if key:
                extracted_data[key] = b.get("content")

    # Inspect fields of the model (Pydantic v2 / v1 compatible)
    if hasattr(model_class, "model_fields"):
        fields = model_class.model_fields
    elif hasattr(model_class, "__fields__"):
        fields = model_class.__fields__
    else:
        fields = {}

    paragraphs: List[str] = []
    headers: List[str] = []
    list_items: List[str] = []
    citations: List[int] = []

    for b in blocks:
        kind = b.get("kind")
        content = b.get("content")
        attrs = b.get("attributes", {})

        if "cite" in attrs:
            try:
                citations.append(int(attrs["cite"]))
            except (ValueError, TypeError):
                pass

        if kind == "header":
            headers.append(render_inline(content))
        elif kind == "paragraph":
            paragraphs.append(render_inline(content))
        elif kind == "list_item":
            list_items.append(render_inline(content))

    for field_name in fields.keys():
        if field_name in extracted_data:
            continue

        # Common convention mappings
        if field_name in ("title", "header", "name") and headers:
            extracted_data[field_name] = headers[0]
        elif field_name in ("summary", "description", "content", "body") and paragraphs:
            extracted_data[field_name] = paragraphs[0]
        elif field_name in ("items", "bullets", "points", "list", "tasks") and list_items:
            extracted_data[field_name] = list_items
        elif field_name in ("citations", "cites") and citations:
            extracted_data[field_name] = citations
        elif field_name in ("paragraphs", "sections") and paragraphs:
            extracted_data[field_name] = paragraphs

    return model_class(**extracted_data)


def from_pydantic(instance: Any) -> str:
    """
    Serializes a Pydantic model instance into an idiomatic Strux document.
    """
    try:
        from pydantic import BaseModel
    except ImportError:
        raise ImportError("Pydantic is required to use 'from_pydantic'. Please install pydantic via 'pip install pydantic'.")

    if not isinstance(instance, BaseModel):
        raise TypeError("instance must be a Pydantic BaseModel instance")

    # Works on Pydantic v1 and v2
    data = instance.model_dump() if hasattr(instance, "model_dump") else instance.dict()

    blocks = []
    for key, val in data.items():
        if key in ("title", "header", "name") and isinstance(val, str):
            blocks.append({"kind": "header", "level": 1, "content": [val], "attributes": {}})
        elif isinstance(val, list) and all(isinstance(x, str) for x in val):
            for item in val:
                blocks.append({"kind": "list_item", "content": [item], "attributes": {}})
        elif isinstance(val, str):
            blocks.append({"kind": "paragraph", "content": [val], "attributes": {}})
        elif isinstance(val, (int, float, bool)):
            blocks.append({"kind": "meta", "content": str(val), "attributes": {"key": key}})

    return ast_to_strux({"version": "1.0", "blocks": blocks})
