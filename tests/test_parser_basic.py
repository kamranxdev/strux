import pytest
from strux import parse, validate, ast_to_strux

def test_simple_parse():
    text = "# Hello {type:header}"
    ast = parse(text)
    assert ast['blocks'][0]['content'] == ['Hello']
    assert ast['blocks'][0]['attributes']['type'] == "header"

def test_quoted_attributes():
    text = 'Text {key:"value with spaces"}'
    ast = parse(text)
    assert ast['blocks'][0]['attributes']['key'] == "value with spaces"

def test_escaped_quotes():
    text = 'Text {key:"val \\"inner\\""}'
    ast = parse(text)
    assert ast['blocks'][0]['attributes']['key'] == 'val "inner"'

def test_table_parsing():
    text = "| A | B |"
    ast = parse(text)
    assert ast['blocks'][0]['kind'] == 'table'
    assert ast['blocks'][0]['content'] == [['A', 'B']]

def test_table_escaped_pipe():
    text = "| A | B\\|C |"
    ast = parse(text)
    assert ast['blocks'][0]['content'][0][1] == "B|C"

def test_validation_fail():
    text = "| A | B |\n| C |"
    ast = parse(text)
    with pytest.raises(ValueError):
        validate(ast)

def test_round_trip():
    text = "# Title {a:1}\nAnd text."
    ast = parse(text)
    out = ast_to_strux(ast)
    assert "Title {a:1}" in out
