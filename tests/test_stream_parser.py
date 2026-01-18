import pytest
import os
from strux import StreamParser

def test_feed_single_line():
    sp = StreamParser()
    blocks = sp.feed("# Hello\n")
    assert len(blocks) == 1
    assert blocks[0]['kind'] == 'header'
    assert blocks[0]['content'][0] == 'Hello'

def test_feed_fragmented():
    sp = StreamParser()
    b1 = sp.feed("# He")
    assert len(b1) == 0
    b2 = sp.feed("llo\n")
    assert len(b2) == 1
    assert b2[0]['kind'] == 'header'
    assert b2[0]['content'][0] == 'Hello'

def test_feed_multiline_buffer():
    sp = StreamParser()
    # Feed two lines at once
    blocks = sp.feed("- Item 1\n- Item 2\n")
    assert len(blocks) == 2
    assert blocks[0]['kind'] == 'list_item'
    assert blocks[1]['kind'] == 'list_item'

def test_code_block_state():
    sp = StreamParser()
    # Start Code
    b1 = sp.feed("``` python\n")
    assert len(b1) == 0 # Code block not finished
    assert sp.state == 'CODE'
    
    # Body
    b2 = sp.feed("print('hi')\n")
    assert len(b2) == 0
    
    # End
    b3 = sp.feed("```\n")
    assert len(b3) == 1
    assert b3[0]['kind'] == 'code'
    assert b3[0]['language'] == 'python'
    assert "print('hi')" in b3[0]['content']

def test_tool_block_state():
    sp = StreamParser()
    sp.feed("@tool test arg:1\n")
    sp.feed("body\n")
    blocks = sp.feed("@endtool\n")
    
    assert len(blocks) == 1
    assert blocks[0]['kind'] == 'tool'
    assert blocks[0]['name'] == 'test'
    assert blocks[0]['content'].strip() == 'body'

def test_table_parsing():
    sp = StreamParser()
    sp.feed("| A | B |\n") # Implicit start table
    sp.feed("| 1 | 2 |\n") # Row 2 attached to same table
    blocks = sp.feed("") # No new line
    assert len(blocks) == 0
    
    # Close table by feeding a non-table line
    blocks = sp.feed("\n") 
    
    # Should get the table block now
    assert len(blocks) == 1
    assert blocks[0]['kind'] == 'table'
    assert len(blocks[0]['content']) == 2
    assert blocks[0]['content'][0] == ['A', 'B']
    assert blocks[0]['content'][1] == ['1', '2']

def test_close_flush():
    sp = StreamParser()
    blocks = sp.feed("# Header") # No newline
    assert len(blocks) == 0
    
    final_blocks = sp.close()
    assert len(final_blocks) == 1
    assert final_blocks[0]['kind'] == 'header'

def test_def_context():
    sp = StreamParser()
    sp.feed("@def name: World\n")
    blocks = sp.feed("# Hello {{name}}\n")
    assert len(blocks) == 1
    assert blocks[0]['content'][0] == 'Hello World'

