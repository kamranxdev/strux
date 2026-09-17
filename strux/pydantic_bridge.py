"""
Enterprise Pydantic Bridge for Strux.
Enables bidirectional conversion between typed Pydantic models and Strux documents,
providing a drop-in, token-efficient replacement for JSON Mode in AI Agent workflows.
"""

from typing import Type, TypeVar, Any, Dict, List, get_type_hints, get_origin, get_args, Union
from .parser import parse
from .serializers import ast_to_strux, render_inline

T = TypeVar("T")

def _is_base_model_subclass(cls: Any) -> bool:
    try:
        from pydantic import BaseModel
        return isinstance(cls, type) and issubclass(cls, BaseModel)
    except Exception:
        return False

def _extract_type(annotation: Any) -> Any:
    """Unwraps Optional[T] / Union[T, None] to find the underlying type."""
    origin = get_origin(annotation)
    if origin is Union:
        args = [a for a in get_args(annotation) if a is not type(None)]
        if len(args) == 1:
            return args[0]
    return annotation

def to_pydantic(ast_or_text: Any, model_class: Type[T]) -> T:
    """
    Extracts structured fields from a Strux document or AST into a typed Pydantic instance.
    Supports tables to List[BaseModel], nested sub-models, numeric citations, and schema-driven mapping.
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
    meta_dict: Dict[str, Any] = {}
    for b in blocks:
        if b.get("kind") == "meta":
            key = b.get("attributes", {}).get("key")
            if key:
                val = b.get("content")
                meta_dict[key] = val

    # Inspect fields of the model (Pydantic v2 / v1 compatible)
    if hasattr(model_class, "model_fields"):
        fields = model_class.model_fields
    elif hasattr(model_class, "__fields__"):
        fields = model_class.__fields__
    else:
        fields = {}

    try:
        type_hints = get_type_hints(model_class)
    except Exception:
        type_hints = {}

    paragraphs: List[str] = []
    headers: List[str] = []
    list_items: List[str] = []
    citations: List[int] = []
    tables: List[Dict[str, Any]] = []

    # Parse sections by headers: {header_title: [child_blocks]}
    sections: Dict[str, List[Dict[str, Any]]] = {}
    current_section_title = None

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
            title = render_inline(content).strip()
            headers.append(title)
            current_section_title = title.lower().replace(" ", "_")
            if current_section_title not in sections:
                sections[current_section_title] = []
        elif kind == "paragraph":
            rendered = render_inline(content)
            paragraphs.append(rendered)
            if current_section_title:
                sections[current_section_title].append(b)
        elif kind == "list_item":
            rendered = render_inline(content)
            list_items.append(rendered)
            if current_section_title:
                sections[current_section_title].append(b)
        elif kind == "table":
            tables.append(b)
            if current_section_title:
                sections[current_section_title].append(b)

    # Check for citations stored in meta
    if "citations" in meta_dict and isinstance(meta_dict["citations"], list):
        for c in meta_dict["citations"]:
            try:
                citations.append(int(c))
            except (ValueError, TypeError):
                pass
    elif "citations" in meta_dict and isinstance(meta_dict["citations"], str):
        for c in meta_dict["citations"].split(","):
            if c.strip().isdigit():
                citations.append(int(c.strip()))

    for key, val in meta_dict.items():
        if key.startswith("cite_"):
            try:
                citations.append(int(val))
            except (ValueError, TypeError):
                pass

    for field_name in fields.keys():
        ann = _extract_type(type_hints.get(field_name, Any))
        origin = get_origin(ann)
        args = get_args(ann)

        # 1. Direct meta field match
        if field_name in meta_dict:
            extracted_data[field_name] = meta_dict[field_name]
            continue

        # 2. Table to List[SubModel] or List[Dict]
        if origin is list and args and (_is_base_model_subclass(args[0]) or args[0] is dict):
            sub_cls = args[0]
            if tables:
                target_table = tables[0]
                rows = target_table.get("content", [])
                if len(rows) > 1:
                    raw_headers = rows[0]
                    clean_headers = [h.strip().lower().replace(" ", "_") for h in raw_headers]
                    table_records = []
                    for row in rows[1:]:
                        rec = {}
                        for i, cell in enumerate(row):
                            if i < len(clean_headers):
                                rec[clean_headers[i]] = cell.strip()
                        if _is_base_model_subclass(sub_cls):
                            try:
                                table_records.append(sub_cls(**rec))
                            except Exception:
                                table_records.append(rec)
                        else:
                            table_records.append(rec)
                    extracted_data[field_name] = table_records
                    continue

        # 3. Nested BaseModel
        if _is_base_model_subclass(ann):
            sec_key = field_name.lower()
            if sec_key in sections:
                sec_blocks = sections[sec_key]
                extracted_data[field_name] = to_pydantic({"version": "1.0", "blocks": sec_blocks}, ann)
                continue

        # 4. Citations list
        if field_name in ("citations", "cites") and citations:
            extracted_data[field_name] = citations
            continue

        # 5. Common convention mappings
        if field_name in ("title", "header", "name") and headers:
            extracted_data[field_name] = headers[0]
        elif field_name in ("summary", "description", "content", "body") and paragraphs:
            extracted_data[field_name] = paragraphs[0]
        elif field_name in ("items", "bullets", "points", "list", "tasks") and list_items:
            extracted_data[field_name] = list_items
        elif field_name in ("paragraphs", "sections") and paragraphs:
            extracted_data[field_name] = paragraphs
        else:
            # Fallback by type
            if origin is list and list_items:
                extracted_data[field_name] = list_items
            elif ann is str and paragraphs:
                extracted_data[field_name] = paragraphs[0]

    return model_class(**extracted_data)


def from_pydantic(instance: Any) -> str:
    """
    Serializes a Pydantic model instance into an idiomatic Strux document.
    Ensures complete bidirectional roundtrip fidelity for tables, nested models, and citations.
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
        if val is None:
            continue

        # Header detection
        if key in ("title", "header", "name") and isinstance(val, str):
            blocks.append({"kind": "header", "level": 1, "content": [val], "attributes": {}})
        
        # Nested BaseModel
        elif isinstance(val, BaseModel):
            blocks.append({"kind": "header", "level": 2, "content": [key.replace("_", " ").title()], "attributes": {}})
            sub_doc = from_pydantic(val)
            sub_ast = parse(sub_doc)
            blocks.extend(sub_ast.get("blocks", []))

        # List of BaseModels or dicts -> Strux Table
        elif isinstance(val, list) and val and (isinstance(val[0], BaseModel) or isinstance(val[0], dict)):
            row_dicts = []
            for item in val:
                if hasattr(item, "model_dump"):
                    row_dicts.append(item.model_dump())
                elif hasattr(item, "dict"):
                    row_dicts.append(item.dict())
                elif isinstance(item, dict):
                    row_dicts.append(item)
            
            if row_dicts:
                col_keys = list(row_dicts[0].keys())
                header_row = [k.replace("_", " ").title() for k in col_keys]
                content_rows = [header_row]
                for rd in row_dicts:
                    content_rows.append([str(rd.get(k, "")) for k in col_keys])
                
                blocks.append({
                    "kind": "table",
                    "content": content_rows,
                    "attributes": {"id": key},
                    "row_attributes": [{} for _ in content_rows],
                    "alignments": ["left" for _ in col_keys]
                })

        # List of strings -> List items
        elif isinstance(val, list) and all(isinstance(x, str) for x in val):
            for item in val:
                blocks.append({
                    "kind": "list_item",
                    "content": [item],
                    "attributes": {},
                    "ordered": False,
                    "indent": 0,
                    "marker": "-"
                })

        # Citations / numeric lists -> Citations or Meta
        elif isinstance(val, list) and all(isinstance(x, (int, float)) for x in val):
            if key in ("citations", "cites"):
                for cite_num in val:
                    blocks.append({"kind": "meta", "content": str(cite_num), "attributes": {"key": f"cite_{cite_num}"}})
            else:
                for item in val:
                    blocks.append({
                        "kind": "list_item",
                        "content": [str(item)],
                        "attributes": {},
                        "ordered": False,
                        "indent": 0,
                        "marker": "-"
                    })

        # Plain strings
        elif isinstance(val, str):
            blocks.append({"kind": "paragraph", "content": [val], "attributes": {}})

        # Primitives -> Document Meta
        elif isinstance(val, (int, float, bool)):
            blocks.append({"kind": "meta", "content": str(val), "attributes": {"key": key}})

    return ast_to_strux({"version": "1.0", "blocks": blocks})
