import re
import shlex
import os

# Regex Definitions
RX_META = re.compile(r"^@meta (?P<key>[a-zA-Z0-9_]+):(?P<val>.+)$")
RX_HEADER = re.compile(r"^# (?P<content>.+?)(?P<attrs> \{.*\})?$")
RX_LIST = re.compile(r"^- (?P<content>.+?)(?P<attrs> \{.*\})?$")
RX_QUOTE = re.compile(r"^> (?P<content>.+?)(?P<attrs> \{.*\})?$")
RX_CODE_START = re.compile(r"^``` (?P<lang>\w+)$")
RX_CODE_END = re.compile(r"^```$")
RX_TOOL_START = re.compile(r"^@tool (?P<name>\w+) (?P<args>.*)$")
RX_TOOL_END = re.compile(r"^@endtool$")
RX_TABLE = re.compile(r"^\|(?P<content>.+)\|(?P<attrs> \{.*\})?$")
RX_ATTRS_BLOCK = re.compile(r" \{(?P<body>.*)\}$")
RX_IMPORT = re.compile(r'^@import "(?P<path>.*)"$')
RX_DEF = re.compile(r'^@def (?P<key>\w+): (?P<val>.*)$')
RX_VAR = re.compile(r'\{\{(?P<key>\w+)\}\}')

# Helper for parsing attribute string: key:val key:"val with space"
def parse_attr_body(body_str):
    if not body_str: return {}
    
    # We implement a simple scanner for key:value pairs
    attrs = {}
    
    # State machine for parsing attributes
    # States: KEY, EXPECT_COLON, VALUE
    
    idx = 0
    n = len(body_str)
    
    while idx < n:
        # Skip whitespace
        while idx < n and body_str[idx].isspace():
            idx += 1
        
        if idx >= n: break
        
        # Parse Key
        key_start = idx
        while idx < n and (body_str[idx].isalnum() or body_str[idx] == '_'):
            idx += 1
        
        key = body_str[key_start:idx]
        if not key:
            raise ValueError(f"Expected key at index {key_start}")
            
        # Expect Colon
        if idx >= n or body_str[idx] != ':':
             raise ValueError(f"Expected ':' after key '{key}' at index {idx}")
        idx += 1 # Skip colon
        
        # Parse Value
        if idx >= n:
             raise ValueError(f"Expected value for key '{key}' at index {idx}")
             
        if body_str[idx] == '"':
            # Quoted value
            val_start = idx + 1
            idx += 1
            val_parts = []
            while idx < n:
                char = body_str[idx]
                if char == '\\':
                    if idx + 1 < n:
                         val_parts.append(body_str[idx+1])
                         idx += 2
                    else:
                        raise ValueError("Unfinished escape sequence")
                elif char == '"':
                    break
                else:
                    val_parts.append(char)
                    idx += 1
            else:
                 raise ValueError(f"Unclosed quote for key '{key}'")
            
            value = "".join(val_parts)
            idx += 1 # Skip closing quote
            
        else:
            # Unquoted value
            val_start = idx
            while idx < n and not body_str[idx].isspace():
                idx += 1
            value = body_str[val_start:idx]
            
        attrs[key] = value

    return attrs

def parse_attrs(text):
    if not text: return {}
    m = RX_ATTRS_BLOCK.search(text)
    if not m: return {}
    try:
        return parse_attr_body(m.group("body"))
    except ValueError as e:
        # If parsing fails, we could treat it as raw text or raise. 
        # Strict mode -> raise
        raise ValueError(f"Available attributes syntax error: {e}")

def substitute_vars(text, context):
    if not context or not text: return text
    def replace(match):
        key = match.group('key')
        return context.get(key, match.group(0)) # Return original if not found
    return RX_VAR.sub(replace, text)


# Inline Parsing

def parse_inline(text):
    nodes = []
    cursor = 0
    length = len(text)
    
    while cursor < length:
        # Check for block math ($$) or inline math ($) along with other tokens
        # Note: We must check for $$ first in the regex or logic, but regex 'Or' matches first that satisfies left-to-right?
        # Actually standard re.search with alternatives tries them in order. So put \$\$ before \$.
        m = re.search(r'(`|\*|_|!\[|\[|\\|\$\$|\$)', text[cursor:])
        
        if not m:
            rem = text[cursor:]
            if rem:
                 nodes.append(rem)
            break
            
        match_start = cursor + m.start()
        
        if match_start > cursor:
            nodes.append(text[cursor:match_start])
            
        token = m.group(0)
        cursor = match_start
        
        if token == '\\':
            if cursor + 1 < length:
                nodes.append(text[cursor+1])
                cursor += 2
            else:
                nodes.append('\\')
                cursor += 1
                
        elif token == '`':
            end = text.find('`', cursor + 1)
            if end != -1:
                nodes.append({'kind': 'code', 'text': text[cursor+1:end]})
                cursor = end + 1
            else:
                nodes.append('`')
                cursor += 1
                
        elif token == '*':
            found_end = False
            for i in range(cursor + 1, length):
                if text[i] == '*' and text[i-1] != '\\':
                    inner_text = text[cursor+1:i]
                    inner_nodes = parse_inline(inner_text)
                    nodes.append({'kind': 'bold', 'content': inner_nodes})
                    cursor = i + 1
                    found_end = True
                    break
            if not found_end:
                 nodes.append('*')
                 cursor += 1
                 
        elif token == '_':
            found_end = False
            for i in range(cursor + 1, length):
                if text[i] == '_' and text[i-1] != '\\':
                    inner_text = text[cursor+1:i]
                    inner_nodes = parse_inline(inner_text)
                    nodes.append({'kind': 'italic', 'content': inner_nodes})
                    cursor = i + 1
                    found_end = True
                    break
            if not found_end:
                 nodes.append('_')
                 cursor += 1

        elif token == '[':
            link_text_end = -1
            depth = 0
            for i in range(cursor + 1, length):
                if text[i] == ']' and text[i-1] != '\\':
                    if depth == 0:
                        link_text_end = i
                        break
                    else:
                        depth -= 1
                elif text[i] == '[' and text[i-1] != '\\':
                    depth += 1
            
            if link_text_end != -1:
                url_start = link_text_end + 1
                if url_start < length and text[url_start] == '(':
                    url_end = text.find(')', url_start + 1) 
                    if url_end != -1:
                        link_text = text[cursor+1:link_text_end]
                        url = text[url_start+1:url_end]
                        inner_nodes = parse_inline(link_text)
                        nodes.append({'kind': 'link', 'content': inner_nodes, 'url': url})
                        cursor = url_end + 1
                        continue
            nodes.append('[')
            cursor += 1

        elif token == '![':
            link_text_end = -1
            scan_start = cursor + 2
            try:
                curr = scan_start
                while curr < length:
                    if text[curr] == ']' and text[curr-1] != '\\':
                        link_text_end = curr
                        break
                    curr += 1
            except:
                pass

            if link_text_end != -1:
                url_start = link_text_end + 1
                if url_start < length and text[url_start] == '(':
                    url_end = text.find(')', url_start + 1)
                    if url_end != -1:
                        alt_text = text[scan_start:link_text_end]
                        url = text[url_start+1:url_end]
                        nodes.append({'kind': 'image', 'text': alt_text, 'url': url})
                        cursor = url_end + 1
                        continue
            nodes.append('![')
            cursor += 2

        elif token == '$$':
            found_end = False
            # Find next $$
            end_search_start = cursor + 2
            # Simple linear scan for unescaped $$
            # We can use text.find or a loop
            i = end_search_start
            while i < length - 1: # need at least 2 chars for $$
                if text[i:i+2] == '$$' and text[i-1] != '\\':
                     math_content = text[end_search_start:i]
                     nodes.append({'kind': 'math', 'text': math_content, 'display': True})
                     cursor = i + 2
                     found_end = True
                     break
                i += 1
            
            if not found_end:
                 # treat as literal $$
                 nodes.append('$$')
                 cursor += 2

        elif token == '$':
            found_end = False
            for i in range(cursor + 1, length):
                if text[i] == '$' and text[i-1] != '\\':
                    math_content = text[cursor+1:i]
                    nodes.append({'kind': 'math', 'text': math_content, 'display': False})
                    cursor = i + 1
                    found_end = True
                    break
            if not found_end:
                 nodes.append('$')
                 cursor += 1

    # Merge adjacent strings
    final_nodes = []
    for node in nodes:
        if isinstance(node, str):
            if final_nodes and isinstance(final_nodes[-1], str):
                final_nodes[-1] += node
            else:
                final_nodes.append(node)
        else:
            final_nodes.append(node)

    return final_nodes

def _parse_lines(lines, context=None, base_path="."):
    blocks = []
    state = 'NORMAL'
    current_block = None
    
    if context is None: context = {}
    
    for i, line in enumerate(lines):
        # ... logic as before ...
        clean_line = line.rstrip('\n\r')
        
        # Check for Def first
        m = RX_DEF.match(clean_line)
        if m:
            key = m.group('key')
            val = m.group('val').strip()
            # Val might contain inline variables?
            val = substitute_vars(val, context)
            context[key] = val
            continue

        # Check for Import
        m = RX_IMPORT.match(clean_line)
        if m:
            raw_path = m.group('path')
            rel_path = substitute_vars(raw_path, context)
            abs_path = os.path.normpath(os.path.join(base_path, rel_path))
            
            if not os.path.exists(abs_path):
                 raise ValueError(f"Imported file not found: {abs_path}")
            
            with open(abs_path, 'r', encoding='utf-8') as f:
                imported_text = f.read()
                
            imported_base = os.path.dirname(abs_path)
            imported_blocks = _parse_lines(imported_text.split('\n'), context, imported_base)
            blocks.extend(imported_blocks)
            continue
            
        clean_line = substitute_vars(clean_line, context)
        
        if state == 'CODE':
            if RX_CODE_END.match(clean_line):
                blocks.append(current_block)
                state = 'NORMAL'; current_block = None
            else:
                current_block['content'] += ("\n" if current_block['content'] else "") + clean_line
            continue
            
        if state == 'TOOL':
            if RX_TOOL_END.match(clean_line):
                blocks.append(current_block)
                state = 'NORMAL'; current_block = None
            else:
                current_block['content'] += ("\n" if current_block['content'] else "") + clean_line
            continue
            
        if not clean_line.strip(): continue
        
        # Meta
        m = RX_META.match(clean_line)
        if m:
            blocks.append({'kind': 'meta', 'content': m.group('val').strip(), 'attributes': {'key': m.group('key')}})
            continue

        # Code Block Start
        m = RX_CODE_START.match(clean_line)
        if m:
            state = 'CODE'
            current_block = {'kind': 'code', 'language': m.group('lang'), 'content': '', 'attributes': {}}
            continue
            
        # Tool Block Start
        m = RX_TOOL_START.match(clean_line)
        if m:
            state = 'TOOL'
            current_block = {'kind': 'tool', 'name': m.group('name'), 'args': m.group('args'), 'content': '', 'attributes': {}}
            continue

        # Header
        m = RX_HEADER.match(clean_line)
        if m:
            content = parse_inline(m.group('content').strip())
            blocks.append({'kind': 'header', 'content': content, 'attributes': parse_attrs(m.group('attrs'))})
            continue

        # List
        m = RX_LIST.match(clean_line)
        if m:
            content = parse_inline(m.group('content').strip())
            blocks.append({'kind': 'list_item', 'content': content, 'attributes': parse_attrs(m.group('attrs'))})
            continue

        # Quote
        m = RX_QUOTE.match(clean_line)
        if m:
            content = parse_inline(m.group('content').strip())
            blocks.append({'kind': 'quote', 'content': content, 'attributes': parse_attrs(m.group('attrs'))})
            continue
            
        # Table
        m_table = RX_TABLE.match(clean_line)
        if m_table:
            raw_content = m_table.group("content")
            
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
            
            # TODO: Table cells act like inline text? For now keep strings or parse? 
            # Plan didn't specify table update, but schema says "array of array of string". 
            # Wait, schemas says : "content": { "type": "array", "items": { "type": "array", "items": { "type": "string" } } }
            # So table cells are still strings. I should NOT parse inline for table cells unless I change schema.
            # I'll keep table cells as strings for now to match schema.
            
            if blocks and blocks[-1]['kind'] == 'table':
                blocks[-1]['content'].append(cells)
            else:
                attrs = parse_attrs(m_table.group("attrs"))
                blocks.append({'kind': 'table', 'content': [cells], 'attributes': attrs})
            continue

        # Paragraph (Default)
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
            blocks.append({'kind': 'paragraph', 'content': content, 'attributes': attrs})

    if state != 'NORMAL':
        raise ValueError(f"Unexpected end of file in {state} state")
        
    return blocks

def parse(text, base_path="."):
    blocks = _parse_lines(text.split('\n'), context={}, base_path=base_path)
    return {'version': '1.0', 'blocks': blocks}
