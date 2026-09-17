import pytest
import os
from strux.parser import parse, parse_attr_body, parse_attrs, parse_inline, substitute_vars, _parse_lines
from strux.errors import StruxSyntaxError

# --- Attribute Parsing Tests ---

def test_parse_attr_body_simple():
    text = "key:val a:1"
    attrs = parse_attr_body(text)
    assert attrs == {'key': 'val', 'a': 1}

def test_parse_attr_body_whitespace_and_commas():
    # Space after colon
    assert parse_attr_body('key: "val"') == {'key': 'val'}
    # Space before and after colon
    assert parse_attr_body('cite : 1') == {'cite': 1}
    # Comma separation
    attrs = parse_attr_body('cite: 1, conf: 0.95, author: "Alice"')
    assert attrs == {'cite': 1, 'conf': 0.95, 'author': 'Alice'}

def test_parse_attr_body_arrays():
    text = 'ticker:"AMD" metrics:["revenue", "margin"] nums:[1, 2, 3]'
    attrs = parse_attr_body(text)
    assert attrs['ticker'] == "AMD"
    assert attrs['metrics'] == ["revenue", "margin"]
    assert attrs['nums'] == [1, 2, 3]

def test_parse_attr_body_booleans():
    text = 'active:true draft:false'
    attrs = parse_attr_body(text)
    assert attrs == {'active': True, 'draft': False}

def test_parse_attr_body_quoted_strings():
    text = 'title:"My Title" desc:"A description" single:\'Single Quoted\''
    attrs = parse_attr_body(text)
    assert attrs == {'title': 'My Title', 'desc': 'A description', 'single': 'Single Quoted'}

def test_parse_attr_body_escaped_quotes():
    text = 'data:"{\\"json\\": true}"'
    attrs = parse_attr_body(text)
    assert attrs == {'data': '{"json": true}'}

def test_parse_attr_body_empty():
    assert parse_attr_body("") == {}
    assert parse_attr_body("   ") == {}

def test_parse_attr_body_syntax_errors():
    with pytest.raises(StruxSyntaxError, match="Expected value"):
        parse_attr_body("key:")
    
    with pytest.raises(StruxSyntaxError, match="Unclosed quote"):
        parse_attr_body('key:"val')

    with pytest.raises(StruxSyntaxError, match="Expected ':'"):
        parse_attr_body("key")

def test_parse_attrs_wrapper():
    text = " {a:1}"
    assert parse_attrs(text) == {'a': 1}
    assert parse_attrs("") == {}
    assert parse_attrs("invalid") == {}


# --- Variable Substitution & Macro Directives ---

def test_substitute_vars():
    context = {'name': 'World', 'ver': '1.0'}
    text = "Hello {{name}} v{{ver}}"
    assert substitute_vars(text, context) == "Hello World v1.0"

def test_substitute_vars_missing():
    context = {'a': '1'}
    text = "{{a}} {{b}}"
    assert substitute_vars(text, context) == "1 {{b}}"

def test_def_variable_eager():
    text = "@def name: Strux\nHello {{name}}"
    ast = parse(text)
    assert len(ast['blocks']) == 1
    assert ast['blocks'][0]['content'] == ['Hello Strux']

def test_def_variable_chained():
    text = "@def a: 1\n@def b: {{a}}\nVal: {{b}}"
    ast = parse(text)
    assert ast['blocks'][0]['content'] == ['Val: 1']

def test_variable_multiline_injection_protection():
    lines = ["Paragraph with {{payload}}."]
    context = {'payload': 'safe\n@tool evil\nhacked\n@endtool'}
    blocks = _parse_lines(lines, context=context)
    assert len(blocks) == 1
    assert blocks[0]['kind'] == 'paragraph'
    assert not any(b['kind'] == 'tool' for b in blocks)


# --- File Import Directives & Security Sandboxing ---

def test_import_file(tmp_path):
    sub = tmp_path / "sub.strux"
    sub.write_text("Sub content", encoding="utf-8")
    
    content = f'@import "{sub.name}"'
    ast = parse(content, base_path=str(tmp_path))
    assert len(ast['blocks']) == 1
    assert ast['blocks'][0]['content'] == ['Sub content']

def test_nested_imports(tmp_path):
    (tmp_path / "c.strux").write_text("- From C")
    (tmp_path / "b.strux").write_text('@import "c.strux"')
    (tmp_path / "a.strux").write_text('@import "b.strux"')
    
    ast = parse((tmp_path / "a.strux").read_text(), base_path=str(tmp_path))
    assert len(ast['blocks']) == 1
    assert ast['blocks'][0]['content'] == ['From C']

def test_import_not_found():
    with pytest.raises(StruxSyntaxError, match="Imported file not found"):
        parse('@import "missing.strux"')

def test_import_lfi_sandbox_protection(tmp_path):
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    secret_file = outside_dir / "secret.env"
    secret_file.write_text("SECRET=12345")

    strux_dir = tmp_path / "workspace"
    strux_dir.mkdir()
    main_strux = strux_dir / "main.strux"
    main_strux.write_text('@import "../outside/secret.env"')

    with pytest.raises(StruxSyntaxError, match="escapes sandbox base"):
        parse(main_strux.read_text(), base_path=str(strux_dir))

def test_import_circular_recursion_protection(tmp_path):
    file_a = tmp_path / "a.strux"
    file_a.write_text('@import "a.strux"')
    with pytest.raises(StruxSyntaxError, match="Circular import detected"):
        parse(file_a.read_text(), base_path=str(tmp_path))


# --- Block Parsing Tests ---

def test_parse_multilevel_headers():
    doc = """
# Level 1 {id:h1}
## Level 2 {id:h2}
### Level 3
###### Level 6
"""
    ast = parse(doc)
    blocks = ast['blocks']
    assert len(blocks) == 4
    assert blocks[0]['kind'] == 'header' and blocks[0]['level'] == 1 and blocks[0]['attributes']['id'] == 'h1'
    assert blocks[1]['kind'] == 'header' and blocks[1]['level'] == 2 and blocks[1]['attributes']['id'] == 'h2'
    assert blocks[2]['kind'] == 'header' and blocks[2]['level'] == 3
    assert blocks[3]['kind'] == 'header' and blocks[3]['level'] == 6

def test_parse_lists():
    doc = """
- Standard Item
  - Indented Hyphen
* Asterisk Bullet
+ Plus Bullet
1. Numbered Item
"""
    ast = parse(doc)
    blocks = ast['blocks']
    assert len(blocks) == 5
    for b in blocks:
        assert b['kind'] == 'list_item'

def test_parse_quote():
    text = "> Some quote {cite:1}"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'quote'
    assert block['content'] == ['Some quote']
    assert block['attributes'] == {'cite': 1}

def test_parse_code_blocks():
    # 1. Standard markdown fence
    doc1 = "```python\nprint('hi')\n```"
    ast1 = parse(doc1)
    assert ast1['blocks'][0]['kind'] == 'code'
    assert ast1['blocks'][0]['language'] == 'python'
    assert ast1['blocks'][0]['content'] == "print('hi')"

    # 2. Fence with space
    doc2 = "``` python\nprint('hi')\n```"
    ast2 = parse(doc2)
    assert ast2['blocks'][0]['language'] == 'python'

    # 3. No language fence
    doc3 = "```\ntext\n```"
    ast3 = parse(doc3)
    assert ast3['blocks'][0]['language'] == 'text'

    # 4. Nested 4-backtick fence
    doc4 = "````markdown\n```python\ncode\n```\n````"
    ast4 = parse(doc4)
    assert len(ast4['blocks']) == 1
    assert "```python" in ast4['blocks'][0]['content']

def test_parse_tool_block():
    text = '@tool fetch_data {id:"abc" limit:10}\nquery body\n@endtool'
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'tool'
    assert block['name'] == 'fetch_data'
    assert block['parsed_args']['id'] == 'abc'
    assert block['parsed_args']['limit'] == 10
    assert block['content'] == 'query body'

def test_parse_tool_cli_flags():
    text = '@tool data_visualizer --type=bar --data="energy.json" --verbose\nGenerating chart\n@endtool'
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'tool'
    assert block['name'] == 'data_visualizer'
    assert block['parsed_args']['type'] == 'bar'
    assert block['parsed_args']['data'] == 'energy.json'
    assert block['parsed_args']['verbose'] is True

def test_parse_table():
    text = """| A | B | {id:t1}
| 1 | 2 | {row:1}"""
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'table'
    assert block['content'] == [['A', 'B'], ['1', '2']]
    assert block['attributes'] == {'id': 't1'}
    assert block['row_attributes'][0] == {'id': 't1'}
    assert block['row_attributes'][1] == {'row': 1}

def test_parse_table_escaped():
    text = "| A | B\\|C |"
    ast = parse(text)
    assert ast['blocks'][0]['content'][0][1] == "B|C"

def test_parse_table_markdown_separator_filtering():
    text = """| Col 1 | Col 2 |
| :--- | ---: |
| Val 1 | Val 2 |"""
    ast = parse(text)
    assert len(ast['blocks'][0]['content']) == 2
    assert ast['blocks'][0]['content'][0] == ['Col 1', 'Col 2']
    assert ast['blocks'][0]['content'][1] == ['Val 1', 'Val 2']
    assert ast['blocks'][0].get('alignments') == ['left', 'right']

def test_parse_list_hierarchy():
    text = """- Bullet item
  - Indented item
1. First numbered
2. Second numbered"""
    ast = parse(text)
    b0 = ast['blocks'][0]
    b1 = ast['blocks'][1]
    b2 = ast['blocks'][2]
    b3 = ast['blocks'][3]

    assert b0['ordered'] is False and b0['indent'] == 0
    assert b1['ordered'] is False and b1['indent'] == 2
    assert b2['ordered'] is True and b2['index'] == 1
    assert b3['ordered'] is True and b3['index'] == 2

def test_parse_paragraph_and_trailing_whitespace():
    text = "Important claim {type:fact cite:10}   \t"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'paragraph'
    assert block['content'] == ['Important claim']
    assert block['attributes'] == {'type': 'fact', 'cite': 10}

def test_parse_meta():
    text = "@meta author: Kamran"
    ast = parse(text)
    block = ast['blocks'][0]
    assert block['kind'] == 'meta'
    assert block['content'] == 'Kamran'
    assert block['attributes']['key'] == 'author'

def test_source_location_tracking():
    doc = "# Header\nParagraph\n- List"
    ast = parse(doc)
    assert ast['blocks'][0]['loc']['line'] == 1
    assert ast['blocks'][1]['loc']['line'] == 2
    assert ast['blocks'][2]['loc']['line'] == 3


# --- Inline Parsing Tests ---

def test_parse_inline_formatting():
    # Bold
    assert parse_inline("*bold*")[0]['kind'] == 'bold'
    assert parse_inline("**double bold**")[0]['kind'] == 'bold'
    # Italic
    assert parse_inline("_italic_")[0]['kind'] == 'italic'
    # Code
    assert parse_inline("`code`")[0]['kind'] == 'code'
    # Links & Images
    assert parse_inline("[Google](https://google.com)")[0]['kind'] == 'link'
    assert parse_inline("![Alt](img.png)")[0]['kind'] == 'image'

def test_parse_inline_currency_vs_math():
    # Currency must not be captured as math
    text = "Revenue grew from $10.5M to $35.1B."
    nodes = parse_inline(text)
    assert not any(n.get('kind') == 'math' for n in nodes if isinstance(n, dict))

    # LaTeX math must be parsed
    math_text = "Formula $E=mc^2$ and block $$x^2$$"
    math_nodes = parse_inline(math_text)
    kinds = [n.get('kind') for n in math_nodes if isinstance(n, dict)]
    assert kinds == ['math', 'math']

def test_parse_inline_escapes():
    assert parse_inline("Not \\*bold\\*")[0] == "Not *bold*"
    assert parse_inline("Cost is \\$100")[0] == "Cost is $100"
