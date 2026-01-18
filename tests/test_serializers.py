import pytest
import json
from strux import parse, ast_to_strux, ast_to_json, json_to_ast

def test_round_trip_simple():
    text = "# Hello {id:1}"
    ast = parse(text)
    generated = ast_to_strux(ast)
    # Generated might differ in spacing but should parse back to same content/attrs
    ast2 = parse(generated)
    assert ast['blocks'][0]['content'] == ast2['blocks'][0]['content']
    assert ast['blocks'][0]['attributes'] == ast2['blocks'][0]['attributes']

def test_round_trip_complex():
    text = """@meta author:me
# Title {a:1}
- List {b:2}
> Quote
``` python
print('hi')
```
| A | B |
| 1 | 2 |
@tool search q:test
run it
@endtool
"""
    ast = parse(text)
    generated = ast_to_strux(ast)
    ast2 = parse(generated)
    
    # Deep comparison
    # Helper to strip empty attributes if they differ (parser might add empty dict)
    assert len(ast['blocks']) == len(ast2['blocks'])
    for b1, b2 in zip(ast['blocks'], ast2['blocks']):
        assert b1['kind'] == b2['kind']
        assert b1.get('content') == b2.get('content')
        assert b1.get('attributes') == b2.get('attributes')

def test_ast_json_serialization():
    text = "Hello"
    ast = parse(text)
    json_str = ast_to_json(ast)
    ast_loaded = json_to_ast(json_str)
    assert ast == ast_loaded

def test_escape_attributes():
    # Serializer should escape quotes in attributes
    ast = {'blocks': [{'kind': 'paragraph', 'content': 'Hi', 'attributes': {'msg': 'Hello "World"'}}]}
    # We can't easily run ast_to_strux on partial AST if functions expect specific structure, 
    # but let's try or mock.
    # Actually ast_to_strux iterates blocks.
    out = ast_to_strux(ast)
    assert 'msg:"Hello \\"World\\""' in out
