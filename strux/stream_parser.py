import re
import os
from enum import Enum
from typing import NamedTuple, Any, List, Generator
from .parser import (
    RX_META, RX_HEADER, RX_LIST, RX_QUOTE, RX_CODE_START,
    RX_TOOL_START, RX_TOOL_END, RX_TABLE, RX_TABLE_SEPARATOR, RX_ATTRS_BLOCK,
    RX_IMPORT, RX_DEF, RX_VAR,
    parse_attrs, parse_inline, substitute_vars, parse_attr_body, parse_tool_args
)

class StreamEventType(str, Enum):
    BLOCK_START = "block_start"
    DELTA = "delta"
    BLOCK_END = "block_end"

class StreamEvent(NamedTuple):
    event_type: StreamEventType
    kind: str
    data: Any

class StreamParser:
    def __init__(self, context=None, base_path=".", max_depth=10):
        self.buffer = ""
        self.state = 'NORMAL'
        self.current_block = None
        self.context = context if context is not None else {}
        self.base_path = base_path
        self.pending_blocks = []
        self.max_depth = max_depth
        self.depth = 0
        self.visited_paths = set()
        self._partial_emitted = 0

    def feed_events(self, chunk: str) -> Generator[StreamEvent, None, None]:
        """
        Progressive event-driven streaming: yields fine-grained events as tokens arrive,
        eliminating UI freeze during long code block, table, or tool generation.
        Emits strictly incremental deltas without buffer duplication.
        """
        self.buffer += chunk

        while True:
            newline_pos = self.buffer.find('\n')
            if newline_pos == -1:
                # If inside code, tool, or paragraph, yield incremental partial token delta
                if self.buffer:
                    unemitted = self.buffer[self._partial_emitted:]
                    if unemitted:
                        target_kind = self.state.lower()
                        yield StreamEvent(StreamEventType.DELTA, target_kind, unemitted)
                        self._partial_emitted = len(self.buffer)
                break

            line = self.buffer[:newline_pos]
            self.buffer = self.buffer[newline_pos+1:]
            unemitted = line[self._partial_emitted:]
            self._partial_emitted = 0

            # Yield remaining delta for the line if in streaming block
            if self.state in ('CODE', 'TOOL'):
                yield StreamEvent(StreamEventType.DELTA, self.state.lower(), unemitted + "\n")
            elif self.state == 'NORMAL' and unemitted and not line.strip().startswith(('#', '-', '*', '+', '|', '>', '@', '`', '~')):
                yield StreamEvent(StreamEventType.DELTA, 'normal', unemitted)

            # Check for block transitions
            old_state = self.state
            block = self._process_line(line)

            # Flush any pending blocks (such as completed tables)
            if self.pending_blocks:
                for pblock in self.pending_blocks:
                    yield StreamEvent(StreamEventType.BLOCK_END, pblock.get('kind', 'block'), pblock)
                self.pending_blocks = []

            if old_state != self.state and self.state != 'NORMAL':
                yield StreamEvent(StreamEventType.BLOCK_START, self.state.lower(), self.current_block)

            if block:
                yield StreamEvent(StreamEventType.BLOCK_END, block.get('kind', 'block'), block)

    def feed(self, chunk: str) -> List[Any]:
        self.buffer += chunk
        new_blocks = []
        
        while True:
            newline_pos = self.buffer.find('\n')
            if newline_pos == -1:
                break
                
            line = self.buffer[:newline_pos]
            self.buffer = self.buffer[newline_pos+1:]
            
            block = self._process_line(line)
            if block:
                new_blocks.append(block)
                
        result = list(self.pending_blocks) + new_blocks
        self.pending_blocks = []
        return result

    def close(self) -> List[Any]:
        result = []
        if self.buffer:
           block = self._process_line(self.buffer)
           if block: result.append(block)
           
        if self.current_block:
             result.append(self.current_block)
             self.current_block = None
             self.state = 'NORMAL'
             
        result = list(self.pending_blocks) + result
        self.pending_blocks = []
        return result

    def close_events(self) -> Generator[StreamEvent, None, None]:
        """Flushes remaining buffers and yields final block events."""
        final_blocks = self.close()
        for block in final_blocks:
            yield StreamEvent(StreamEventType.BLOCK_END, block.get('kind', 'block'), block)

    def _process_line(self, line):
        clean_line = line.rstrip('\r\n')
        if self.state != 'CODE':
            clean_line = clean_line.rstrip()
        
        # Check Table State Continuation
        if self.state == 'TABLE':
            m_table = RX_TABLE.match(clean_line)
            if m_table:
                if RX_TABLE_SEPARATOR.match(clean_line):
                    from .parser import _parse_table_alignments
                    self.current_block['alignments'] = _parse_table_alignments(clean_line)
                    return None
                row, row_attrs = self._parse_table_row(m_table)
                self.current_block['content'].append(row)
                if 'row_attributes' not in self.current_block:
                    self.current_block['row_attributes'] = [self.current_block.get('attributes', {})]
                self.current_block['row_attributes'].append(row_attrs)
                return None
            else:
                table_block = self.current_block
                self.current_block = None
                self.state = 'NORMAL'
                self.pending_blocks.append(table_block)
                pass 

        # Check Def
        m = RX_DEF.match(clean_line)
        if m:
            key = m.group('key')
            val = m.group('val').strip()
            val = substitute_vars(val, self.context)
            self.context[key] = val
            return None

        # Check Import with sandboxing
        m = RX_IMPORT.match(clean_line)
        if m:
            if self.depth >= self.max_depth:
                return None
            raw_path = m.group('path')
            rel_path = substitute_vars(raw_path, self.context)
            norm_base = os.path.abspath(self.base_path)
            abs_path = os.path.abspath(os.path.join(norm_base, rel_path))
            try:
                common = os.path.commonpath([abs_path, norm_base])
                if common != norm_base or abs_path in self.visited_paths:
                    return None
            except ValueError:
                return None
            
            if os.path.exists(abs_path):
                try:
                    self.visited_paths.add(abs_path)
                    with open(abs_path, 'r', encoding='utf-8') as f:
                        imported_text = f.read()
                    lines = imported_text.split('\n')
                    old_depth = self.depth
                    self.depth += 1
                    for l in lines:
                        blk = self._process_line(l)
                        if blk: self.pending_blocks.append(blk)
                    self.depth = old_depth
                except Exception:
                    pass
            return None

        clean_line = substitute_vars(clean_line, self.context)

        # STATE: CODE
        if self.state == 'CODE':
            closing_fence = self.current_block.get('fence', '```')
            if clean_line.strip() == closing_fence:
                blk = self.current_block
                self.current_block = None
                self.state = 'NORMAL'
                return blk
            else:
                self.current_block['content'] += ("\n" if self.current_block['content'] else "") + clean_line
            return None

        # STATE: TOOL
        if self.state == 'TOOL':
            if RX_TOOL_END.match(clean_line):
                blk = self.current_block
                self.current_block = None
                self.state = 'NORMAL'
                return blk
            else:
                self.current_block['content'] += ("\n" if self.current_block['content'] else "") + clean_line
            return None

        if not clean_line.strip():
            return None

        # Start Blocks

        # Meta
        m = RX_META.match(clean_line)
        if m:
            return {'kind': 'meta', 'content': m.group('val').strip(), 'attributes': {'key': m.group('key')}}

        # Code
        m = RX_CODE_START.match(clean_line)
        if m:
            self.state = 'CODE'
            fence = m.group('fence')
            lang = m.group('lang') or 'text'
            self.current_block = {'kind': 'code', 'fence': fence, 'language': lang, 'content': '', 'attributes': {}}
            return None

        # Tool
        m = RX_TOOL_START.match(clean_line)
        if m:
            self.state = 'TOOL'
            raw_args = (m.group('args') or '').strip()
            parsed_args = parse_tool_args(raw_args)
            self.current_block = {
                'kind': 'tool',
                'name': m.group('name'),
                'args': raw_args,
                'parsed_args': parsed_args,
                'content': '',
                'attributes': {}
            }
            return None

        # Table Start
        m_table = RX_TABLE.match(clean_line)
        if m_table:
            if RX_TABLE_SEPARATOR.match(clean_line):
                return None
            self.state = 'TABLE'
            row, row_attrs = self._parse_table_row(m_table)
            self.current_block = {
                'kind': 'table',
                'content': [row],
                'attributes': row_attrs,
                'row_attributes': [row_attrs],
                'alignments': []
            }
            return None

        # Header
        m = RX_HEADER.match(clean_line)
        if m:
            level = len(m.group('level'))
            content = parse_inline(m.group('content').strip())
            return {'kind': 'header', 'level': level, 'content': content, 'attributes': parse_attrs(m.group('attrs'))}

        # List
        m = RX_LIST.match(clean_line)
        if m:
            content = parse_inline(m.group('content').strip())
            marker = m.group('marker')
            ordered = marker.endswith('.')
            indent = len(m.group('indent'))
            index = int(marker[:-1]) if ordered else None
            return {
                'kind': 'list_item',
                'content': content,
                'attributes': parse_attrs(m.group('attrs')),
                'ordered': ordered,
                'indent': indent,
                'marker': marker,
                'index': index
            }

        # Quote
        m = RX_QUOTE.match(clean_line)
        if m:
            content = parse_inline(m.group('content').strip())
            return {'kind': 'quote', 'content': content, 'attributes': parse_attrs(m.group('attrs'))}

        # Paragraph
        m_attrs = RX_ATTRS_BLOCK.search(clean_line)
        content_str = clean_line
        attrs = {}
        if m_attrs:
            try:
                potential_attrs = parse_attr_body(m_attrs.group("body"))
                content_str = clean_line[:m_attrs.start()]
                attrs = potential_attrs
            except ValueError:
                pass
        
        if content_str.strip():
            content = parse_inline(content_str.strip())
            return {'kind': 'paragraph', 'content': content, 'attributes': attrs}

        return None

    def _parse_table_row(self, match):
        raw_content = match.group("content")
        cells = []
        curr_cell = []
        cidx = 0
        cn = len(raw_content)
        while cidx < cn:
            if raw_content[cidx] == '\\':
                if cidx + 1 < cn:
                    curr_cell.append(raw_content[cidx+1])
                    cidx += 2
                else:
                    curr_cell.append('\\')
                    cidx += 1
            elif raw_content[cidx] == '|':
                cells.append("".join(curr_cell).strip())
                curr_cell = []
                cidx += 1
            else:
                curr_cell.append(raw_content[cidx])
                cidx += 1
        cells.append("".join(curr_cell).strip())
        row_attrs = parse_attrs(match.group("attrs"))
        return cells, row_attrs
