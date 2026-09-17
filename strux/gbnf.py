"""
GBNF (GGML BNF) Grammar Generator for Strux.
Enables Grammar-Constrained Decoding for llama.cpp, vLLM, and Outlines,
mathematically guaranteeing that an LLM outputs 100% valid Strux syntax.
"""

from typing import Any, Type, get_type_hints, get_origin, get_args, Union

STRUX_GBNF = r'''root ::= (line)*
line ::= (meta-line | def-line | import-line | header-line | list-line | quote-line | table-line | tool-block | code-block | paragraph-line | empty-line) "\n"

meta-line ::= "@meta " [a-zA-Z0-9_]+ ":" [^\r\n]+
def-line ::= "@def " [a-zA-Z0-9_]+ ": " [^\r\n]+
import-line ::= "@import \"" [^\r\n"]+ "\""
header-line ::= "#" ("#" | "##" | "###" | "####" | "#####")? " " text-content (opt-attrs)?
list-line ::= ("  ")* ("- " | "* " | "+ " | [0-9]+ ". ") text-content (opt-attrs)?
quote-line ::= "> " text-content (opt-attrs)?
table-line ::= "|" (table-cell "|")+ (opt-attrs)?
table-cell ::= [^|\r\n]+

paragraph-line ::= text-content (opt-attrs)?
empty-line ::= [ \t]*

code-block ::= "```" [a-zA-Z0-9_]* "\n" code-content "\n```"
code-content ::= ([^\n]* "\n")* [^\n]*

tool-block ::= "@tool " [a-zA-Z0-9_]+ [^\n]* "\n" tool-content "\n@endtool"
tool-content ::= ([^\n]* "\n")* [^\n]*

opt-attrs ::= " {" attr-item ((" " | ", ") attr-item)* "}"
attr-item ::= [a-zA-Z0-9_]+ ":" attr-value
attr-value ::= [a-zA-Z0-9_:./-]+ | "\"" [^"\r\n]* "\"" | "'" [^'\r\n]* "'" | "[" (attr-value ("," " "? attr-value)*)? "]"

text-content ::= inline-element+
inline-element ::= bold | italic | code-inline | math-inline | math-block | link | var-ref | plain-text

var-ref ::= "{{" [a-zA-Z0-9_]+ "}}"
bold ::= "*" [^*\r\n]+ "*" | "**" [^*\r\n]+ "**"
italic ::= "_" [^_\r\n]+ "_"
code-inline ::= "`" [^`\r\n]+ "`"
math-inline ::= "$" [^$\r\n]+ "$"
math-block ::= "$$" [^$\r\n]+ "$$"
link ::= "[" [^\]\r\n]+ "](" [^)\r\n]+ ")"
plain-text ::= [^\r\n`*_$\[\]|\\]+
'''

def get_strux_gbnf() -> str:
    """Return the universal GBNF grammar specification for Strux."""
    return STRUX_GBNF

def pydantic_to_gbnf(model_class: Any) -> str:
    """
    Dynamically compile a Pydantic model into a GBNF grammar.
    Enforces that local LLMs generate Strux matching the target model schema.
    """
    try:
        from pydantic import BaseModel
    except ImportError:
        return STRUX_GBNF

    if not isinstance(model_class, type) or not issubclass(model_class, BaseModel):
        return STRUX_GBNF

    fields = model_class.model_fields if hasattr(model_class, "model_fields") else getattr(model_class, "__fields__", {})
    try:
        type_hints = get_type_hints(model_class)
    except Exception:
        type_hints = {}

    root_parts = []
    custom_rules = []

    for name, field in fields.items():
        ann = type_hints.get(name, str)
        origin = get_origin(ann)
        args = get_args(ann)

        if name in ("title", "header", "name") and ann is str:
            root_parts.append(f'"# " [^\r\n]+ "\\n\\n"')
        elif origin is list and args and isinstance(args[0], type) and issubclass(args[0], BaseModel):
            sub_model = args[0]
            sub_fields = sub_model.model_fields if hasattr(sub_model, "model_fields") else getattr(sub_model, "__fields__", {})
            header_cells = " | ".join(k.replace('_', ' ').title() for k in sub_fields.keys())
            row_cells = " | ".join(f'[^|\\r\\n]+' for _ in sub_fields)
            rule_name = f"table-{name}"
            custom_rules.append(f'{rule_name} ::= "| {header_cells} |\\n" ("| {row_cells} |\\n")+ "\\n"')
            root_parts.append(rule_name)
        elif origin is list and args and args[0] is str:
            rule_name = f"list-{name}"
            custom_rules.append(f'{rule_name} ::= ("- " [^\r\n]+ "\\n")+ "\\n"')
            root_parts.append(rule_name)
        elif ann is str:
            root_parts.append(f'[^\r\n]+ "\\n\\n"')
        elif ann in (int, float, bool):
            root_parts.append(f'"@meta {name}:" [^\r\n]+ "\\n"')

    if not root_parts:
        return STRUX_GBNF

    root_rule = "root ::= " + " ".join(root_parts)
    all_rules = [root_rule] + custom_rules
    return "\n".join(all_rules) + "\n"
