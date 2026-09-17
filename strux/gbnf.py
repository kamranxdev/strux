"""
GBNF (GGML BNF) Grammar Generator for Strux.
Enables Grammar-Constrained Decoding for llama.cpp, vLLM, and Outlines,
mathematically guaranteeing that an LLM outputs 100% valid Strux syntax.
"""

STRUX_GBNF = r'''root ::= (line)*
line ::= (meta-line | header-line | list-line | quote-line | table-line | tool-block | code-block | paragraph-line | empty-line) "\n"

meta-line ::= "@meta " [a-zA-Z0-9_]+ ":" [^\r\n]+
header-line ::= "#" ("#" | "##" | "###" | "####" | "#####")? " " text-content (opt-attrs)?
list-line ::= "- " text-content (opt-attrs)?
quote-line ::= "> " text-content (opt-attrs)?
table-line ::= "|" (table-cell "|")+ (opt-attrs)?
table-cell ::= [^|\r\n]+

paragraph-line ::= text-content (opt-attrs)?
empty-line ::= [ \t]*

code-block ::= "```" [a-zA-Z0-9_]* "\n" code-content "\n```"
code-content ::= ([^\n]* "\n")* [^\n]*

tool-block ::= "@tool " [a-zA-Z0-9_]+ [^\n]* "\n" tool-content "\n@endtool"
tool-content ::= ([^\n]* "\n")* [^\n]*

opt-attrs ::= " {" attr-item (" " attr-item)* "}"
attr-item ::= [a-zA-Z0-9_]+ ":" attr-value
attr-value ::= [a-zA-Z0-9_:./-]+ | "\"" [^"\r\n]* "\""

text-content ::= inline-element+
inline-element ::= bold | italic | code-inline | math-inline | math-block | link | plain-text

bold ::= "*" [^*\r\n]+ "*" | "**" [^*\r\n]+ "**"
italic ::= "_" [^_\r\n]+ "_"
code-inline ::= "`" [^`\r\n]+ "`"
math-inline ::= "$" [^$\r\n]+ "$"
math-block ::= "$$" [^$\r\n]+ "$$"
link ::= "[" [^\]\r\n]+ "](" [^)\r\n]+ ")"
plain-text ::= [a-zA-Z0-9 .,!?:;'"_/\-+=%~@#&()<>]+
'''

def get_strux_gbnf() -> str:
    """Return the GBNF grammar specification for Strux."""
    return STRUX_GBNF
