import pytest
from strux import parse, validate

def test_duplicate_meta_keys():
    text = "@meta author:me\n@meta author:you"
    ast = parse(text)
    with pytest.raises(ValueError, match="Duplicate meta key"):
        validate(ast)

def test_tool_missing_name():
    # Helper to create AST manually for hard-to-parse invalid states
    ast = {'version': '1.0', 'blocks': [{'kind': 'tool', 'args': '', 'attributes': {}, 'name': ''}]} 
    with pytest.raises(ValueError, match="missing name"):
        validate(ast)

def test_code_missing_language():
    ast = {'version': '1.0', 'blocks': [{'kind': 'code', 'content': 'print', 'attributes': {}, 'language': ''}]}
    with pytest.raises(ValueError, match="missing language identifier"):
        validate(ast)

def test_valid_meta():
    text = "@meta author:me\n@meta version:1.0"
    ast = parse(text)
    assert validate(ast) is True

def test_table_rectangularity_valid():
    text = "| A | B |\n| 1 | 2 |"
    ast = parse(text)
    assert validate(ast) is True

def test_table_rectangularity_invalid():
    text = "| A | B |\n| 1 |"
    ast = parse(text)
    with pytest.raises(ValueError, match="Table at block .* is not rectangular"):
        validate(ast)

def test_fact_missing_cite_or_url():
    text = "Some fact {type:fact}"
    ast = parse(text)
    with pytest.raises(ValueError, match="missing mandatory 'cite' or 'url'"):
        validate(ast)

def test_fact_valid():
    text = "Some fact {type:fact cite:1}"
    ast = parse(text)
    assert validate(ast) is True

    text2 = "Some fact {type:fact url:example.com}"
    ast2 = parse(text2)
    assert validate(ast2) is True

def test_stat_missing_conf():
    text = "Statistic {type:stat}"
    ast = parse(text)
    with pytest.raises(ValueError, match="missing mandatory 'conf'"):
        validate(ast)

def test_stat_valid():
    text = "Statistic {type:stat conf:0.95}"
    ast = parse(text)
    assert validate(ast) is True

def test_citation_format_invalid():
    # cite must be integer
    text = "Fact {cite:abc}"
    ast = parse(text)
    with pytest.raises(ValueError, match="invalid citation format"):
        validate(ast)

def test_confidence_format_invalid():
    text = "Stat {type:stat conf:high}"
    ast = parse(text)
    with pytest.raises(ValueError, match="invalid confidence"):
        validate(ast)

def test_confidence_range_invalid():
    text = "Stat {type:stat conf:1.5}"
    ast = parse(text)
    with pytest.raises(ValueError, match="invalid confidence"):
        validate(ast)
