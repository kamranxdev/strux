import pytest
import os
import sys
import json
from unittest.mock import patch
from strux import parse, validate, ast_to_strux, ast_to_html, ast_to_markdown

def test_full_workflow_complex_file(tmp_path):
    content = """@meta version: 1.0
@meta author: IntegrationTest

# Main Title {id:main}

- Item 1 {checked:true}
- Item 2

> A wise quote {source:unknown}

``` python
def foo(): pass
```

| ID | Name |
| 1  | Test | {width:full}

@tool search q:integration
executing...
@endtool

@def var: 123
Some text with value.
Value: {{var}}
"""
    f = tmp_path / "complex.strux"
    f.write_text(content, encoding="utf-8")
    
    # 1. Parse
    ast = parse(content)
    
    # 2. Validate
    assert validate(ast) is True
    
    # 3. Check content
    blocks = ast['blocks']
    assert blocks[0]['kind'] == 'meta'
    assert blocks[2]['kind'] == 'header'
    
    # Check variable substitution
    last_block = blocks[-1]
    assert "Value: 123" in last_block['content'][0]

def test_readme_analyst_report_end_to_end():
    report = """@meta type: "financial_report"
@meta date: "2024-Q3"
@def ticker: "NVDA"

# Equity Research: {{ticker}} {sector:"Technology" rating:"Buy"}

## Executive Summary
Strong datacenter demand continues to drive outperformance. {cite:1 sentiment:positive}
- Revenue grew 105% YoY to $35.1B. {cite:2 type:stat conf:1.0}
- Gross margins expanded to 75%. {cite:2 type:stat conf:1.0}

## Valuation
| Metric | 2024A | 2025E | {id:valuation_table}
| P/E    | 65x   | 45x   | {source:"Bloomberg"}
| EPS    | $1.20 | $2.45 | {confidence:0.9}

@tool get_competitor_analysis {ticker:"AMD" metrics:["revenue", "margin"]}
Analyzing AMD Q3 results for comparative benchmarking...
@endtool"""

    # 1. Parse
    ast = parse(report)
    assert len(ast['blocks']) > 0

    # 2. Validate
    assert validate(ast) is True

    # 3. Transpile to HTML
    html_out = ast_to_html(ast)
    assert "<h1>Equity Research: NVDA</h1>" in html_out or "<h1>Equity Research: &quot;NVDA&quot;</h1>" in html_out
    assert "<table>" in html_out

    # 4. Transpile to Markdown
    md_out = ast_to_markdown(ast)
    assert "# Equity Research" in md_out
    assert "| Metric | 2024A | 2025E |" in md_out

    # 5. Roundtrip serialization
    serialized = ast_to_strux(ast)
    ast2 = parse(serialized)
    assert validate(ast2) is True

def test_cli_integration(tmp_path, capsys):
    f = tmp_path / "cli_test.strux"
    f.write_text("# Hello {type:header}", encoding="utf-8")
    
    from strux.cli import main
    with patch.object(sys, 'argv', ['strux', 'parse', str(f)]):
        main()
    
    out, err = capsys.readouterr()
    assert '"kind": "header"' in out
    
    with patch.object(sys, 'argv', ['strux', 'validate', str(f)]):
        main()
    out, err = capsys.readouterr()
    assert "Validation Successful" in out
