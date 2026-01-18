import re
import os
from .parser import (
    RX_META, RX_HEADER, RX_LIST, RX_QUOTE, RX_CODE_START, RX_CODE_END,
    RX_TOOL_START, RX_TOOL_END, RX_TABLE, RX_ATTRS_BLOCK, RX_IMPORT, RX_DEF, RX_VAR,
    parse_attrs, parse_inline, substitute_vars, parse_attr_body
)

class StreamParser:
    def __init__(self, context=None, base_path="."):
        self.buffer = ""
        self.state = 'NORMAL'
        self.current_block = None
        self.context = context if context is not None else {}
        self.base_path = base_path
        self.pending_blocks = []

    def feed(self, chunk):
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

    def close(self):
        result = []
        # Process remaining buffer
        if self.buffer:
           block = self._process_line(self.buffer)
           if block: result.append(block)
           
        # If still in a block, emit it
        # Specifically for Table, we need to flush it.
        if self.current_block:
             result.append(self.current_block)
             self.current_block = None
             self.state = 'NORMAL'
             
        result = list(self.pending_blocks) + result
        self.pending_blocks = []
        return result

    def _process_line(self, line):
        clean_line = line.rstrip('\r')
        
        # Check Table State Continuation
        if self.state == 'TABLE':
            m_table = RX_TABLE.match(clean_line)
            if m_table:
                # Continue Table
                row = self._parse_table_row(m_table)
                self.current_block['content'].append(row)
                return None
            else:
                # End Table
                table_block = self.current_block
                self.current_block = None
                self.state = 'NORMAL'
                self.pending_blocks.append(table_block)
                # Fall through to process this line as normal (non-table)
                # We interpret this line again from scratch
                pass 

        # Check Def
        m = RX_DEF.match(clean_line)
        if m:
            key = m.group('key')
            val = m.group('val').strip()
            val = substitute_vars(val, self.context)
            self.context[key] = val
            return None

        # Check Import
        m = RX_IMPORT.match(clean_line)
        if m:
            raw_path = m.group('path')
            rel_path = substitute_vars(raw_path, self.context)
            abs_path = os.path.normpath(os.path.join(self.base_path, rel_path))
            if os.path.exists(abs_path):
                try:
                    with open(abs_path, 'r', encoding='utf-8') as f:
                        imported_text = f.read()
                    lines = imported_text.split('\n')
                    for l in lines:
                        blk = self._process_line(l)
                        if blk: self.pending_blocks.append(blk)
                except Exception:
                    pass
            return None

        clean_line = substitute_vars(clean_line, self.context)

        # STATE: CODE
        if self.state == 'CODE':
            if RX_CODE_END.match(clean_line):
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
            self.current_block = {'kind': 'code', 'language': m.group('lang'), 'content': '', 'attributes': {}}
            return None

        # Tool
        m = RX_TOOL_START.match(clean_line)
        if m:
            self.state = 'TOOL'
            self.current_block = {'kind': 'tool', 'name': m.group('name'), 'args': m.group('args'), 'content': '', 'attributes': {}}
            return None

        # Table Start
        m_table = RX_TABLE.match(clean_line)
        if m_table:
            self.state = 'TABLE'
            row = self._parse_table_row(m_table)
            attrs = parse_attrs(m_table.group("attrs"))
            self.current_block = {'kind': 'table', 'content': [row], 'attributes': attrs}
            return None

        # Header
        m = RX_HEADER.match(clean_line)
        if m:
            content = parse_inline(m.group('content').strip())
            return {'kind': 'header', 'content': content, 'attributes': parse_attrs(m.group('attrs'))}

        # List
        m = RX_LIST.match(clean_line)
        if m:
            content = parse_inline(m.group('content').strip())
            return {'kind': 'list_item', 'content': content, 'attributes': parse_attrs(m.group('attrs'))}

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
        return cells
