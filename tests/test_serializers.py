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


def test_ast_to_html_standalone():
    doc = """# Interactive Report
A paragraph with equation $E = mc^2$.
- Item 1"""
    ast = parse(doc)
    html_out = ast_to_html(ast, standalone=True, title="My Standalone Report")

    assert "<!DOCTYPE html>" in html_out
    assert "<title>My Standalone Report</title>" in html_out
    assert "katex.min.css" in html_out
    assert "katex.min.js" in html_out
    assert "<h1>Interactive Report</h1>" in html_out
    assert "</html>" in html_out


def test_ast_to_html_and_markdown_ordered_lists():
    doc = """1. First step
2. Second step
3. Third step"""
    ast = parse(doc)
    
    # HTML should render <ol> and <li>
    html_out = ast_to_html(ast)
    assert "<ol>" in html_out
    assert "<li>First step</li>" in html_out
    assert "<li>Second step</li>" in html_out
    assert "</ol>" in html_out
    assert "<ul>" not in html_out

    # Markdown should preserve ordered numbers
    md_out = ast_to_markdown(ast)
    assert "1. First step" in md_out
    assert "2. Second step" in md_out
    assert "3. Third step" in md_out


def test_table_column_alignment_serializers():
    doc = """| Metric | Value | Status |
| :--- | :---: | ---: |
| Latency | 25ms | OK |"""
    ast = parse(doc)

    # HTML styles
    html_out = ast_to_html(ast)
    assert '<th style="text-align: left;">Metric</th>' in html_out
    assert '<th style="text-align: center;">Value</th>' in html_out
    assert '<th style="text-align: right;">Status</th>' in html_out
    assert '<td style="text-align: left;">Latency</td>' in html_out
    assert '<td style="text-align: center;">25ms</td>' in html_out
    assert '<td style="text-align: right;">OK</td>' in html_out

    # Markdown separator
    md_out = ast_to_markdown(ast)
    assert "| :--- | :---: | ---: |" in md_out

