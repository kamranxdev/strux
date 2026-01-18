import pytest
from strux.parser import parse, parse_attr_body, parse_attrs, substitute_vars, _parse_lines
import os

# --- Attribute Parsing Tests ---

def test_parse_attr_body_simple():
    text = "key:val a:1"
    attrs = parse_attr_body(text)
    assert attrs == {'key': 'val', 'a': '1'}

def test_parse_attr_body_quoted():
    text = 'title:"My Title" desc:"A description"'
    attrs = parse_attr_body(text)
    assert attrs == {'title': 'My Title', 'desc': 'A description'}

def test_parse_attr_body_escaped_quotes():
    text = 'data:"{\\"json\\": true}"'
    attrs = parse_attr_body(text)
    assert attrs == {'data': '{"json": true}'}

def test_parse_attr_body_mixed():
    text = 'id:123 name:"Test Name" active:true'
    attrs = parse_attr_body(text)
    assert attrs == {'id': '123', 'name': 'Test Name', 'active': 'true'}

def test_parse_attr_body_empty():
    assert parse_attr_body("") == {}
    assert parse_attr_body("   ") == {}

def test_parse_attr_body_errors():
    with pytest.raises(ValueError, match="Expected value"):
        parse_attr_body("key:")
    
    with pytest.raises(ValueError, match="Unclosed quote"):
        parse_attr_body('key:"val')

    with pytest.raises(ValueError, match="Expected ':'"):
        parse_attr_body("key")

def test_parse_attrs_wrapper():
    # The regex RX_ATTRS_BLOCK expects a leading space " {...}"
    text = " {a:1}"
    assert parse_attrs(text) == {'a': '1'}
    assert parse_attrs("") == {}
    assert parse_attrs("invalid") == {} # Should return empty if regex no match

# --- Variable Substitution Tests ---

def test_substitute_vars():
    context = {'name': 'World', 'ver': '1.0'}
    text = "Hello {{name}} v{{ver}}"
    assert substitute_vars(text, context) == "Hello World v1.0"

def test_substitute_vars_missing():
    context = {'a': '1'}
    text = "{{a}} {{b}}"
    assert substitute_vars(text, context) == "1 {{b}}"

# --- Block Parsing Tests ---

def test_parse_header():
    text = "# Title {id:main}"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'header'
    assert block['content'] == ['Title']
    assert block['attributes'] == {'id': 'main'}

def test_parse_list_item():
    text = "- Item 1"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'list_item'
    assert block['content'] == ['Item 1']

def test_parse_quote():
    text = "> Some quote"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'quote'
    assert block['content'] == ['Some quote']

def test_parse_code_block():
    text = "``` python\nprint('hi')\n```"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'code'
    assert block['language'] == 'python'
    assert block['content'] == "print('hi')"

def test_parse_tool_block():
    text = "@tool browse url:example.com\nnavigate\n@endtool"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'tool'
    assert block['name'] == 'browse'
    assert block['args'] == 'url:example.com'
    assert block['content'] == 'navigate'

def test_parse_table():
    # Attributes currently only parsed on creation (first line)
    text = "| A | B | {id:t1}\n| 1 | 2 |"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'table'
    assert block['content'] == [['A', 'B'], ['1', '2']]
    assert block['attributes'] == {'id': 't1'}

def test_parse_table_escaped():
    text = "| A | B\\|C |"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['content'][0][1] == "B|C"

def test_parse_paragraph_with_attrs():
    text = "Just text {align:center}"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'paragraph'
    assert block['content'] == ['Just text']
    assert block['attributes'] == {'align': 'center'}

def test_parse_meta():
    text = "@meta author: Kamran"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'meta'
    assert block['content'] == 'Kamran'
    assert block['attributes']['key'] == 'author'

# --- Definition and Import Tests ---

def test_def_variable():
    text = "@def name: Strux\nHello {{name}}"
    ast = parse(text)
    # The @def line is consumed and not in blocks usually? 
    # Let's check implementation behavior: code says `continue` so it's not a block.
    # But checking if text was substituted.
    assert len(ast['blocks']) == 1
    assert ast['blocks'][0]['content'] == ['Hello Strux']

def test_def_variable_lazy_vs_eager():
    # Implementation checks eager subs for values
    text = "@def a: 1\n@def b: {{a}}\nVal: {{b}}"
    ast = parse(text)
    assert ast['blocks'][0]['content'] == ['Val: 1']

def test_import_file(tmp_path):
    sub = tmp_path / "sub.strux"
    sub.write_text("Sub content", encoding="utf-8")
    
    main_file = tmp_path / "main.strux"
    content = f'@import "{sub.name}"' # Rel path
    # We need to call parse with base_path
    
    # We can mock os.path or just pass the directory of tmp_path
    # Since parse takes text, we simulate reading main file
    ast = parse(content, base_path=str(tmp_path))
    
    assert len(ast['blocks']) == 1
    assert ast['blocks'][0]['content'] == ['Sub content']


def test_import_not_found():
    with pytest.raises(ValueError, match="Imported file not found"):
        parse('@import "missing.strux"')
