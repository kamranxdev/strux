import pytest
from strux import parse, validate
from strux.errors import StruxSyntaxError, StruxValidationError, format_error_context

def test_format_error_context():
    context = format_error_context("key: val", line_no=5, col=1, message="Error here")
    assert "   5 | key: val" in context
    assert "^" in context
    assert "Error here" in context

def test_syntax_error_visual_caret():
    with pytest.raises(StruxSyntaxError) as exc_info:
        parse("# Title\n- Item {bad:}")
    err = str(exc_info.value)
    assert "line 2" in err
    assert "^" in err

def test_validation_error_line_context():
    ast = parse("# Title\nParagraph\nFact {type:fact}")
    with pytest.raises(StruxValidationError) as exc_info:
        validate(ast)
    err = str(exc_info.value)
    assert "line 3" in err
    assert "missing mandatory 'cite' or 'url'" in err
