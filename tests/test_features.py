import pytest
import os
from strux.parser import parse

def test_variable_definition_and_usage():
    text = """
@def version: 1.0.0
@def author: Strux AI

# Release {{version}}
By {{author}}
"""
    result = parse(text)
    blocks = result['blocks']
    
    assert blocks[0]['content'] == ['Release 1.0.0']
    assert blocks[1]['content'] == ['By Strux AI']

def test_variable_in_attributes():
    text = """
@def type: warning
> Attention {type:{{type}}}
"""
    result = parse(text)
    blocks = result['blocks']
    assert blocks[0]['kind'] == 'quote'
    assert blocks[0]['attributes']['type'] == 'warning'

def test_imports(tmp_path):
    # Create a secondary file
    inc_file = tmp_path / "included.strux"
    inc_file.write_text("# Included Header\n- Item 1", encoding='utf-8')
    
    # Create main file
    main_file = tmp_path / "main.strux"
    main_file.write_text(f"""
# Main Title
@import "included.strux"
- Main Item
""", encoding='utf-8')
    
    # Parse main file
    # We need to read it manually or rely on parse handling text?
    # parse() takes text and optional base_path.
    
    text = main_file.read_text(encoding='utf-8')
    # Use str(tmp_path) as base path since main.strux is there
    result = parse(text, base_path=str(tmp_path))
    blocks = result['blocks']
    
    # Expect: Header(Main Title), Header(Included Header), List(Item 1), List(Main Item)
    assert len(blocks) == 4
    assert blocks[0]['content'] == ['Main Title']
    assert blocks[1]['content'] == ['Included Header']
    assert blocks[2]['content'] == ['Item 1']
    assert blocks[3]['content'] == ['Main Item']

def test_nested_imports(tmp_path):
    (tmp_path / "c.strux").write_text("- From C")
    (tmp_path / "b.strux").write_text('@import "c.strux"')
    (tmp_path / "a.strux").write_text('@import "b.strux"')
    
    text = (tmp_path / "a.strux").read_text()
    result = parse(text, base_path=str(tmp_path))
    blocks = result['blocks']
    
    assert len(blocks) == 1
    assert blocks[0]['content'] == ['From C']
