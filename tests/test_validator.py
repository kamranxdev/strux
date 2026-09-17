import pytest
from strux import parse, validate
from strux.errors import StruxValidationError

def test_version_validation():
    with pytest.raises(StruxValidationError, match="Unsupported Strux version"):
        validate({"version": "2.0", "blocks": []})

def test_duplicate_meta_keys():
    text = "@meta author:me\n@meta author:you"
    ast = parse(text)
    with pytest.raises(StruxValidationError, match="Duplicate meta key"):
        validate(ast)

def test_tool_missing_name():
    ast = {'version': '1.0', 'blocks': [{'kind': 'tool', 'args': '', 'attributes': {}, 'name': ''}]} 
    with pytest.raises(StruxValidationError, match="missing name"):
        validate(ast)

def test_code_missing_language():
    ast = {'version': '1.0', 'blocks': [{'kind': 'code', 'content': 'print', 'attributes': {}, 'language': ''}]}
    with pytest.raises(StruxValidationError, match="missing language identifier"):
        validate(ast)

def test_valid_meta():
    text = "@meta author:me\n@meta version:1.0"
    ast = parse(text)
    assert validate(ast) is True

def test_table_rectangularity():
    # Valid rectangular table
    text_valid = "| A | B |\n| 1 | 2 |"
    assert validate(parse(text_valid)) is True

    # Invalid non-rectangular table
    text_invalid = "| A | B |\n| 1 |"
    with pytest.raises(StruxValidationError, match="is not rectangular"):
        validate(parse(text_invalid))

def test_fact_constraints():
    # Missing citation and url
    text = "Some fact {type:fact}"
    with pytest.raises(StruxValidationError, match="missing mandatory 'cite' or 'url'"):
        validate(parse(text))

    # Valid with cite
    assert validate(parse("Some fact {type:fact cite:1}")) is True
    # Valid with url
    assert validate(parse("Some fact {type:fact url:example.com}")) is True

def test_stat_constraints():
    # Missing confidence
    text = "Statistic {type:stat}"
    with pytest.raises(StruxValidationError, match="missing mandatory 'conf'"):
        validate(parse(text))

    # Valid stat
    assert validate(parse("Statistic {type:stat conf:0.95}")) is True

def test_citation_formats():
    # Valid integer citation (from code or AST)
    ast_int = {'version': '1.0', 'blocks': [{'kind': 'paragraph', 'content': ['F'], 'attributes': {'cite': 5}}]}
    assert validate(ast_int) is True

    # Valid digit string citation
    assert validate(parse("Fact {cite:42}")) is True

    # Invalid citation format
    with pytest.raises(StruxValidationError, match="invalid citation format"):
        validate(parse("Fact {cite:abc}"))

def test_confidence_formats():
    # Valid confidence
    assert validate(parse("Stat {type:stat conf:0.5}")) is True

    # Invalid string
    with pytest.raises(StruxValidationError, match="invalid confidence"):
        validate(parse("Stat {type:stat conf:high}"))

    # Out of range (> 1.0)
    with pytest.raises(StruxValidationError, match="invalid confidence"):
        validate(parse("Stat {type:stat conf:1.5}"))

    # Out of range (< 0.0)
    with pytest.raises(StruxValidationError, match="invalid confidence"):
        validate(parse("Stat {type:stat conf:-0.1}"))

    # Explicit rejection of boolean values
    ast_bool = {'version': '1.0', 'blocks': [{'kind': 'paragraph', 'content': ['S'], 'attributes': {'conf': True}}]}
    with pytest.raises(StruxValidationError, match="invalid confidence"):
        validate(ast_bool)

def test_table_row_attribute_validation():
    # Valid table with row metadata
    ast_valid = {
        'version': '1.0',
        'blocks': [{
            'kind': 'table',
            'content': [['A', 'B'], ['C', 'D']],
            'attributes': {},
            'row_attributes': [
                {'type': 'fact', 'cite': 1},
                {'type': 'stat', 'conf': 0.8}
            ]
        }]
    }
    assert validate(ast_valid) is True

    # Row with invalid citation format
    ast_bad_cite = {
        'version': '1.0',
        'blocks': [{
            'kind': 'table',
            'content': [['A', 'B']],
            'attributes': {},
            'row_attributes': [{'cite': 'not_numeric'}]
        }]
    }
    with pytest.raises(StruxValidationError, match="invalid citation format"):
        validate(ast_bad_cite)


def test_validate_heading_hierarchy():
    # Valid hierarchy: H1 -> H2 -> H3
    valid_doc = "# Title\n## Section\n### SubSection"
    assert validate(parse(valid_doc), check_hierarchy=True) is True

    # Invalid hierarchy: H1 -> H3 (skipping H2)
    invalid_doc = "# Title\n### Deep SubSection"
    with pytest.raises(StruxValidationError, match="Heading level skipped"):
        validate(parse(invalid_doc), check_hierarchy=True)

    # Without check_hierarchy=True, it passes
    assert validate(parse(invalid_doc), check_hierarchy=False) is True


def test_lint_document_heading_skip():
    from strux import lint_document
    doc = "# Main Title\n### Skipped Level"
    issues = lint_document(doc)
    skip_issues = [i for i in issues if i.code == "W001"]
    assert len(skip_issues) == 1
    assert "Skipped heading level" in skip_issues[0].message
    assert skip_issues[0].severity == "warning"


def test_lint_document_empty_table():
    from strux import lint_document
    doc = "| Col 1 | Col 2 |"
    issues = lint_document(doc)
    empty_table_issues = [i for i in issues if i.code == "W002"]
    assert len(empty_table_issues) == 1
    assert "no data rows" in empty_table_issues[0].message


def test_lint_document_missing_image_alt():
    from strux import lint_document
    doc = "Here is an image: ![](https://example.com/logo.png)"
    issues = lint_document(doc)
    alt_issues = [i for i in issues if i.code == "W003"]
    assert len(alt_issues) == 1
    assert "Image is missing alt text" in alt_issues[0].message


def test_lint_document_dangling_citation():
    from strux import lint_document
    doc = "# Overview\nThis claim is supported by evidence. {cite:42}"
    issues = lint_document(doc)
    dangling = [i for i in issues if i.code == "W004"]
    assert len(dangling) == 1
    assert "42" in dangling[0].message

    # With matching @meta reference, no warning
    resolved_doc = "@meta cite_42:Source description\n# Overview\nThis claim is supported. {cite:42}"
    assert len([i for i in lint_document(resolved_doc) if i.code == "W004"]) == 0


def test_lint_document_unreferenced_factual_claim():
    from strux import lint_document
    doc = "It was proven that quantum decoherence happens rapidly."
    issues = lint_document(doc)
    claims = [i for i in issues if i.code == "I001"]
    assert len(claims) == 1
    assert "Factual or conclusive claim" in claims[0].message


def test_lint_document_validation_errors():
    from strux import lint_document
    doc = "Unsupported assertion {type:fact}"
    issues = lint_document(doc)
    errors = [i for i in issues if i.severity == "error"]
    assert len(errors) >= 1
    assert errors[0].code == "E002"

