import pytest
import json
from strux import parse, ast_to_strux, ast_to_json, json_to_ast, ast_to_html, ast_to_markdown

def test_ast_to_strux_roundtrip():
    doc = """# Document Title {id:main}
Executive summary with *bold* and _italic_ text. {cite:1}
- Key point 1 {conf:0.95}
- Key point 2
``` python
def run():
    return 42
```
| Col 1 | Col 2 | {id:table}
| Val 1 | Val 2 | {source:internal}
@tool execute {timeout:30}
Executing system action
@endtool"""
    ast = parse(doc)
    reconstructed = ast_to_strux(ast)
    ast2 = parse(reconstructed)

    assert len(ast['blocks']) == len(ast2['blocks'])
    for b1, b2 in zip(ast['blocks'], ast2['blocks']):
        assert b1['kind'] == b2['kind']
        assert b1.get('attributes') == b2.get('attributes')
        assert b1.get('content') == b2.get('content')

def test_ast_json_serialization():
    ast = parse("# Header\nParagraph text.")
    json_str = ast_to_json(ast)
    ast_loaded = json_to_ast(json_str)
    assert ast == ast_loaded

def test_ast_to_html():
    doc = """# Header {id:head}
Paragraph with [Link](https://example.com). {cite:1 conf:0.99}
- List item
``` python
print("code")
```
| A | B |
| 1 | 2 |"""
    ast = parse(doc)
    html_out = ast_to_html(ast)

    assert '<h1 id="head">Header</h1>' in html_out
    assert '<a href="https://example.com">Link</a>' in html_out
    assert '<sup class="strux-cite" data-cite="1">[1]</sup>' in html_out
    assert '<span class="strux-conf" title="Confidence: 99%">(99%)</span>' in html_out
    assert '<ul>' in html_out and '<li>List item</li>' in html_out
    assert '<pre><code class="language-python">' in html_out
    assert '<table>' in html_out and '<th>A</th>' in html_out

def test_ast_to_markdown():
    doc = """# Header
Paragraph. {cite:42}
- Item
| X | Y |
| 1 | 2 |"""
    ast = parse(doc)
    md_out = ast_to_markdown(ast)

    assert "# Header" in md_out
    assert "Paragraph. [42]" in md_out
    assert "- Item" in md_out
    assert "| X | Y |" in md_out
    assert "| --- | --- |" in md_out
    assert "| 1 | 2 |" in md_out
