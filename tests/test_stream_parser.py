import pytest
from strux import StreamParser, StreamEventType

def test_stream_parser_basic():
    sp = StreamParser()
    blocks = sp.feed("# Header\nParagraph\n")
    assert len(blocks) == 2
    assert blocks[0]['kind'] == 'header'
    assert blocks[1]['kind'] == 'paragraph'

def test_stream_parser_multiline_blocks():
    sp = StreamParser()
    assert sp.feed("``` python\n") == []
    assert sp.feed("print('line 1')\n") == []
    blocks = sp.feed("```\n")
    assert len(blocks) == 1
    assert blocks[0]['kind'] == 'code'
    assert blocks[0]['content'] == "print('line 1')"

def test_stream_parser_table_streaming():
    sp = StreamParser()
    assert sp.feed("| A | B |\n") == []
    assert sp.feed("| 1 | 2 |\n") == []
    # Next non-table block flushes the table
    blocks = sp.feed("Paragraph after table\n")
    assert len(blocks) == 2
    assert blocks[0]['kind'] == 'table'
    assert blocks[0]['content'] == [['A', 'B'], ['1', '2']]
    assert blocks[1]['kind'] == 'paragraph'

def test_stream_parser_close_flushes_buffer():
    sp = StreamParser()
    assert sp.feed("Remaining line without newline") == []
    blocks = sp.close()
    assert len(blocks) == 1
    assert blocks[0]['kind'] == 'paragraph'
    assert blocks[0]['content'] == ['Remaining line without newline']

def test_stream_parser_progressive_events():
    sp = StreamParser()
    # Feed code fence
    events1 = list(sp.feed_events("```python\n"))
    assert any(e.event_type == StreamEventType.BLOCK_START for e in events1)

    # Feed delta content
    events2 = list(sp.feed_events("x = 10\n"))
    assert any(e.event_type == StreamEventType.DELTA for e in events2)

    # Close fence
    events3 = list(sp.feed_events("```\n"))
    assert any(e.event_type == StreamEventType.BLOCK_END for e in events3)
