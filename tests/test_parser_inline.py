import pytest
from strux.parser import parse_inline

def test_parse_simple_text():
    text = "Hello World"
    nodes = parse_inline(text)
    assert len(nodes) == 1
    assert nodes[0] == 'Hello World'

def test_parse_bold():
    text = "*bold*"
    nodes = parse_inline(text)
    assert len(nodes) == 1
    assert nodes[0]['kind'] == 'bold'
    assert nodes[0]['content'][0] == 'bold'

def test_parse_italic():
    text = "_italic_"
    nodes = parse_inline(text)
    assert len(nodes) == 1
    assert nodes[0]['kind'] == 'italic'
    assert nodes[0]['content'][0] == 'italic'

def test_parse_inline_code():
    text = "`code`"
    nodes = parse_inline(text)
    assert len(nodes) == 1
    assert nodes[0]['kind'] == 'code'
    assert nodes[0]['text'] == 'code'

def test_parse_link():
    text = "[Link Text](http://example.com)"
    nodes = parse_inline(text)
    assert len(nodes) == 1
    assert nodes[0]['kind'] == 'link'
    assert nodes[0]['url'] == 'http://example.com'
    assert nodes[0]['content'][0] == 'Link Text'

def test_parse_image():
    text = "![Alt Text](image.png)"
    nodes = parse_inline(text)
    assert len(nodes) == 1
    assert nodes[0]['kind'] == 'image'
    assert nodes[0]['url'] == 'image.png'
    assert nodes[0]['text'] == 'Alt Text'

def test_mixed_content():
    text = "Hello *bold* and _italic_"
    nodes = parse_inline(text)
    assert len(nodes) == 4
    assert nodes[0] == 'Hello '
    assert nodes[1]['kind'] == 'bold'
    assert nodes[2] == ' and '
    assert nodes[3]['kind'] == 'italic'


def test_parse_math():
    text = "Energy is $E=mc^2$"
    nodes = parse_inline(text)
    assert len(nodes) == 2
    assert nodes[0] == 'Energy is '
    assert nodes[1]['kind'] == 'math'
    assert nodes[1]['text'] == 'E=mc^2'

def test_parse_math_escaped():
    text = "Cost is \\$100"
    nodes = parse_inline(text)
    assert len(nodes) == 1
    assert nodes[0] == 'Cost is $100'

def test_parse_math_with_escapes_inside():
    # Inside math, we might want to escape $? 
    # Current implementation: if text[i] == '$' and text[i-1] != '\\': break
    # So \$ should be part of content
    text = "$a \\$ b$"
    nodes = parse_inline(text)
    assert len(nodes) == 1
    assert nodes[0]['kind'] == 'math'
    assert nodes[0]['text'] == 'a \\$ b'

    
    # Ideally:
    # Hello (text)
    # *bold* (bold)
    #  and  (text)
    # _italic_ (italic)
    
    # If implemented correctly, empty text nodes should be filtered.

def test_nested_formatting():
    text = "*bold [link](url)*"
    nodes = parse_inline(text)
    assert nodes[0]['kind'] == 'bold'
    assert nodes[0]['content'][0] == 'bold '
    assert nodes[0]['content'][1]['kind'] == 'link'

def test_escape():
    text = "Not \\*bold\\*"
    nodes = parse_inline(text)
    assert nodes[0] == 'Not *bold*' 
