import pytest
import os
import sys
import json
from strux import parse, validate, ast_to_strux
from unittest.mock import patch

def test_full_workflow_complex_file(tmp_path):
    # Create a complex file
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
    # Note: Table attributes on 2nd line might be ignored by parser as seen in unit tests,
    # but that shouldn't cause validation error unless it violates something.
    # Meta check
    assert validate(ast) is True
    
    # 3. Check content
    blocks = ast['blocks']
    assert blocks[0]['kind'] == 'meta'
    assert blocks[2]['kind'] == 'header'
    
    # Check variable substitution
    # The parser handles defs. 
    # The last block should contain "Value: 123"
    last_block = blocks[-1]
    # It's a list of nodes, check first node text
    assert "Value: 123" in last_block['content'][0]

def test_cli_integration(tmp_path, capsys):
    f = tmp_path / "cli_test.strux"
    f.write_text("# Hello {type:header}", encoding="utf-8")
    
    # Simulate CLI Parse
    from strux.cli import main
    with patch.object(sys, 'argv', ['strux', 'parse', str(f)]):
        main()
    
    out, err = capsys.readouterr()
    assert '"kind": "header"' in out
    
    # Simulate CLI Validate
    with patch.object(sys, 'argv', ['strux', 'validate', str(f)]):
        main()
        
    out, err = capsys.readouterr()
    assert "Validation Successful" in out

def test_invalid_integration(tmp_path, capsys):
    f = tmp_path / "bad.strux"
    f.write_text("@meta a:1\n@meta a:2", encoding="utf-8")
    
    from strux.cli import main
    with patch.object(sys, 'argv', ['strux', 'validate', str(f)]):
        with pytest.raises(SystemExit) as e:
            main()
        assert e.value.code == 1
    
    out, err = capsys.readouterr()
    assert "Duplicate meta key" in err
