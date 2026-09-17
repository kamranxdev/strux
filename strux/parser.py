import re
import shlex
import os
import json
from .errors import StruxSyntaxError

# Regex Definitions
RX_META = re.compile(r"^@meta (?P<key>[a-zA-Z0-9_]+):(?P<val>.+)$")
RX_HEADER = re.compile(r"^(?P<level>#{1,6}) (?P<content>.+?)(?P<attrs> \{.*\})?$")
RX_LIST = re.compile(r"^(?P<indent>\s*)(?P<marker>[-*+]|\d+\.) (?P<content>.+?)(?P<attrs> \{.*\})?$")
RX_QUOTE = re.compile(r"^> (?P<content>.+?)(?P<attrs> \{.*\})?$")
RX_CODE_START = re.compile(r"^(?P<fence>`{3,}|~{3,})\s*(?P<lang>\w+)?$")
RX_TOOL_START = re.compile(r"^@tool (?P<name>\w+)(?:\s+(?P<args>.*))?$")
RX_TOOL_END = re.compile(r"^@endtool$")
RX_TABLE = re.compile(r"^\|(?P<content>.+)\|(?P<attrs> \{.*\})?$")
RX_TABLE_SEPARATOR = re.compile(r"^\|(\s*:?-+:?\s*\|)+\s*$")
RX_ATTRS_BLOCK = re.compile(r"\s+\{(?P<body>.*)\}$")
RX_IMPORT = re.compile(r'^@import "(?P<path>.*)"$')
RX_DEF = re.compile(r'^@def (?P<key>\w+): (?P<val>.*)$')
RX_VAR = re.compile(r'\{\{(?P<key>\w+)\}\}')

def _cast_primitive(val_str):
    """Cast unquoted attribute strings to Python native primitives (int, float, bool, None)."""
    if not isinstance(val_str, str):
        return val_str
    low = val_str.lower()
    if low == 'true':
        return True
    if low == 'false':
        return False
    if low in ('null', 'none'):
        return None
    # Check integer
    if re.fullmatch(r"[-+]?\d+", val_str):
        try:
            return int(val_str)
        except ValueError:
            pass
    # Check float
    if re.fullmatch(r"[-+]?\d+\.\d+(?:[eE][-+]?\d+)?", val_str):
        try:
            return float(val_str)
        except ValueError:
            pass
    return val_str

# Helper for parsing attribute string: key:val key:"val with space" key:[1, 2]
def parse_attr_body(body_str, line_no=None, source_line=None):
    if not body_str: return {}
    
    attrs = {}
    idx = 0
    n = len(body_str)
    
    while idx < n:
        # Skip whitespace and optional commas
        while idx < n and (body_str[idx].isspace() or body_str[idx] == ','):
            idx += 1
        
        if idx >= n: break
        
        # Parse Key
        key_start = idx
        while idx < n and (body_str[idx].isalnum() or body_str[idx] == '_'):
            idx += 1
        
        key = body_str[key_start:idx]
        if not key:
            raise StruxSyntaxError(f"Expected key at index {key_start}", line=line_no, col=key_start + 1, source_line=source_line)
            
        # Skip whitespace before colon
        while idx < n and body_str[idx].isspace():
            idx += 1

        # Expect Colon
        if idx >= n or body_str[idx] != ':':
             raise StruxSyntaxError(f"Expected ':' after key '{key}' at index {idx}", line=line_no, col=idx + 1, source_line=source_line)
        idx += 1 # Skip colon
        
        # Skip whitespace after colon
        while idx < n and body_str[idx].isspace():
            idx += 1

        # Parse Value
        if idx >= n:
             raise StruxSyntaxError(f"Expected value for key '{key}' at index {idx}", line=line_no, col=idx + 1, source_line=source_line)
             
        quote_char = body_str[idx]
        if quote_char in ('"', "'"):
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
                        raise StruxSyntaxError("Unfinished escape sequence", line=line_no, col=idx + 1, source_line=source_line)
                elif char == quote_char:
                    break
                else:
                    val_parts.append(char)
                    idx += 1
            else:
                 raise StruxSyntaxError(f"Unclosed quote for key '{key}'", line=line_no, col=val_start, source_line=source_line)
            
            value = "".join(val_parts)
            idx += 1 # Skip closing quote

        elif quote_char == '[':
            # Array/List value: [item1, item2, ...]
            idx += 1
            arr_items = []
            while idx < n:
                while idx < n and (body_str[idx].isspace() or body_str[idx] == ','):
                    idx += 1
                if idx >= n:
                    raise StruxSyntaxError(f"Unclosed array for key '{key}'", line=line_no, source_line=source_line)
                if body_str[idx] == ']':
                    idx += 1
                    break
                
                item_char = body_str[idx]
                if item_char in ('"', "'"):
                    idx += 1
                    item_parts = []
                    while idx < n:
                        c = body_str[idx]
                        if c == '\\':
                            if idx + 1 < n:
                                item_parts.append(body_str[idx+1])
                                idx += 2
                            else:
                                raise StruxSyntaxError("Unfinished escape sequence in array", line=line_no, source_line=source_line)
                        elif c == item_char:
                            break
                        else:
                            item_parts.append(c)
                            idx += 1
                    else:
                        raise StruxSyntaxError(f"Unclosed quote in array for key '{key}'", line=line_no, source_line=source_line)
                    arr_items.append("".join(item_parts))
                    idx += 1
                else:
                    item_start = idx
                    while idx < n and not body_str[idx].isspace() and body_str[idx] not in (',', ']'):
                        idx += 1
                    raw_item = body_str[item_start:idx]
                    arr_items.append(_cast_primitive(raw_item))
            value = arr_items
            
        else:
            # Unquoted value terminates at whitespace or comma
            val_start = idx
            while idx < n and not body_str[idx].isspace() and body_str[idx] != ',':
                idx += 1
            raw_value = body_str[val_start:idx]
            value = _cast_primitive(raw_value)
            
        # Optional comma following value
        if idx < n and body_str[idx] == ',':
            idx += 1

        attrs[key] = value

    return attrs

def parse_attrs(text, line_no=None, source_line=None):
    if not text: return {}
    m = RX_ATTRS_BLOCK.search(text)
    if not m: return {}
    try:
        return parse_attr_body(m.group("body"), line_no=line_no, source_line=source_line)
    except StruxSyntaxError:
        raise
    except ValueError as e:
        raise StruxSyntaxError(f"Available attributes syntax error: {e}", line=line_no, source_line=source_line)

def parse_tool_args(args_str):
    if not args_str:
        return {}
    args_str = args_str.strip()
    if not args_str:
        return {}
    if args_str.startswith('{') and args_str.endswith('}'):
        try:
            return json.loads(args_str)
        except Exception:
            pass
        try:
            return parse_attr_body(args_str[1:-1])
        except Exception:
            pass
    # Parse CLI flags or key=value / key:value pairs (e.g. --type=bar --data="energy_growth.json")
    try:
        tokens = shlex.split(args_str)
        args_dict = {}
        positional = []
        i = 0
        while i < len(tokens):
            token = tokens[i]
            if token.startswith('--'):
                flag = token[2:]
                if '=' in flag:
                    k, v = flag.split('=', 1)
                    args_dict[k] = _cast_primitive(v)
                elif i + 1 < len(tokens) and not tokens[i+1].startswith('-'):
                    args_dict[flag] = _cast_primitive(tokens[i+1])
                    i += 1
                else:
                    args_dict[flag] = True
            elif token.startswith('-') and len(token) > 1:
                flag = token[1:]
                if '=' in flag:
                    k, v = flag.split('=', 1)
                    args_dict[k] = _cast_primitive(v)
                elif i + 1 < len(tokens) and not tokens[i+1].startswith('-'):
                    args_dict[flag] = _cast_primitive(tokens[i+1])
                    i += 1
                else:
                    args_dict[flag] = True
            elif '=' in token:
                k, v = token.split('=', 1)
                args_dict[k] = _cast_primitive(v)
            elif ':' in token:
                k, v = token.split(':', 1)
                args_dict[k] = _cast_primitive(v)
            else:
                positional.append(_cast_primitive(token))
            i += 1
        if positional:
            args_dict['_args'] = positional
        if args_dict:
            return args_dict
    except Exception:
        pass
    return {}

def substitute_vars(text, context):
    if not context or not text: return text
    def replace(match):
        key = match.group('key')
        val = context.get(key, match.group(0))
        if isinstance(val, str) and '\n' in val:
            val = val.replace('\r', '').replace('\n', ' ')
        return val
    return RX_VAR.sub(replace, text)

def _parse_table_alignments(sep_line):
    parts = [p.strip() for p in sep_line.strip().strip('|').split('|')]
    alignments = []
    for p in parts:
        has_left = p.startswith(':')
        has_right = p.endswith(':')
        if has_left and has_right:
            alignments.append('center')
        elif has_right:
            alignments.append('right')
        elif has_left:
            alignments.append('left')
        else:
            alignments.append('left')
    return alignments


# Inline Parsing

def parse_inline(text):
    nodes = []
    cursor = 0
    length = len(text)
    
    while cursor < length:
        m = re.search(r'(`|\*\*|\*|_|!\[|\[|\\|\$\$|\$)', text[cursor:])
        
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

        elif token == '**':
            found_end = False
            for i in range(cursor + 2, length - 1):
                if text[i:i+2] == '**' and text[i-1] != '\\':
                    inner_text = text[cursor+2:i]
                    inner_nodes = parse_inline(inner_text)
                    nodes.append({'kind': 'bold', 'content': inner_nodes})
                    cursor = i + 2
                    found_end = True
                    break
            if not found_end:
                 nodes.append('**')
                 cursor += 2
                 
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
            except Exception:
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
            end_search_start = cursor + 2
            i = end_search_start
            while i < length - 1:
                if text[i:i+2] == '$$' and text[i-1] != '\\':
                     math_content = text[end_search_start:i]
                     nodes.append({'kind': 'math', 'text': math_content, 'display': True})
                     cursor = i + 2
                     found_end = True
                     break
                i += 1
            
            if not found_end:
                 nodes.append('$$')
                 cursor += 2

        elif token == '$':
            is_currency = False
            if cursor + 1 < length and (text[cursor+1].isdigit() or text[cursor+1].isspace()):
                is_currency = True

            found_end = False
            if not is_currency:
                for i in range(cursor + 1, length):
                    if text[i] == '$' and text[i-1] != '\\':
                        if text[i-1] != ' ':
                            math_content = text[cursor+1:i]
                            nodes.append({'kind': 'math', 'text': math_content, 'display': False})
                            cursor = i + 1
                            found_end = True
                            break
                        else:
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

def _parse_lines(lines, context=None, base_path=".", visited_paths=None, depth=0):
    MAX_IMPORT_DEPTH = 10
    if depth > MAX_IMPORT_DEPTH:
        raise StruxSyntaxError(f"Maximum import depth ({MAX_IMPORT_DEPTH}) exceeded. Possible circular import.")
    if visited_paths is None:
        visited_paths = set()

    blocks = []
    state = 'NORMAL'
    current_block = None
    
    if context is None: context = {}
    
    for i, line in enumerate(lines):
        line_no = i + 1
        clean_line = line.rstrip('\n\r')
        if state != 'CODE':
            clean_line = clean_line.rstrip()
        
        # Check for Def first
        m = RX_DEF.match(clean_line)
        if m:
            key = m.group('key')
            val = m.group('val').strip()
            val = substitute_vars(val, context)
            context[key] = val
            continue

        # Check for Import with security sandboxing
        m = RX_IMPORT.match(clean_line)
        if m:
            raw_path = m.group('path')
            rel_path = substitute_vars(raw_path, context)
            norm_base = os.path.abspath(base_path)
            abs_path = os.path.abspath(os.path.join(norm_base, rel_path))
            
            try:
                common = os.path.commonpath([abs_path, norm_base])
                if common != norm_base:
                    raise StruxSyntaxError(f"Security error: import path '{raw_path}' escapes sandbox base '{base_path}'", line=line_no, source_line=clean_line)
            except ValueError:
                raise StruxSyntaxError(f"Security error: import path '{raw_path}' escapes sandbox base '{base_path}'", line=line_no, source_line=clean_line)
            
            if abs_path in visited_paths:
                raise StruxSyntaxError(f"Circular import detected: {abs_path}", line=line_no, source_line=clean_line)
            
            if not os.path.exists(abs_path):
                 raise StruxSyntaxError(f"Imported file not found: {abs_path}", line=line_no, source_line=clean_line)
            
            new_visited = set(visited_paths)
            new_visited.add(abs_path)
            
            with open(abs_path, 'r', encoding='utf-8') as f:
                imported_text = f.read()
                
            imported_base = os.path.dirname(abs_path)
            imported_blocks = _parse_lines(imported_text.split('\n'), context, imported_base, new_visited, depth + 1)
            blocks.extend(imported_blocks)
            continue
            
        clean_line = substitute_vars(clean_line, context)
        
        if state == 'CODE':
            closing_fence = current_block.get('fence', '```')
            if clean_line.strip() == closing_fence:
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
            blocks.append({
                'kind': 'meta',
                'content': m.group('val').strip(),
                'attributes': {'key': m.group('key')},
                'loc': {'line': line_no}
            })
            continue

        # Code Block Start
        m = RX_CODE_START.match(clean_line)
        if m:
            state = 'CODE'
            fence = m.group('fence')
            lang = m.group('lang') or 'text'
            current_block = {
                'kind': 'code',
                'fence': fence,
                'language': lang,
                'content': '',
                'attributes': {},
                'loc': {'line': line_no}
            }
            continue
            
        # Tool Block Start
        m = RX_TOOL_START.match(clean_line)
        if m:
            state = 'TOOL'
            raw_args = (m.group('args') or '').strip()
            parsed_args = parse_tool_args(raw_args)
            current_block = {
                'kind': 'tool',
                'name': m.group('name'),
                'args': raw_args,
                'parsed_args': parsed_args,
                'content': '',
                'attributes': {},
                'loc': {'line': line_no}
            }
            continue

        # Header (Supports # through ######)
        m = RX_HEADER.match(clean_line)
        if m:
            level = len(m.group('level'))
            content = parse_inline(m.group('content').strip())
            attrs = parse_attrs(m.group('attrs'), line_no=line_no, source_line=clean_line)
            blocks.append({
                'kind': 'header',
                'level': level,
                'content': content,
                'attributes': attrs,
                'loc': {'line': line_no}
            })
            continue

        # List (Supports -, *, +, 1. and indented lists)
        m = RX_LIST.match(clean_line)
        if m:
            content = parse_inline(m.group('content').strip())
            attrs = parse_attrs(m.group('attrs'), line_no=line_no, source_line=clean_line)
            marker = m.group('marker')
            ordered = marker.endswith('.')
            indent = len(m.group('indent'))
            index = int(marker[:-1]) if ordered else None
            blocks.append({
                'kind': 'list_item',
                'content': content,
                'attributes': attrs,
                'ordered': ordered,
                'indent': indent,
                'marker': marker,
                'index': index,
                'loc': {'line': line_no}
            })
            continue

        # Quote
        m = RX_QUOTE.match(clean_line)
        if m:
            content = parse_inline(m.group('content').strip())
            attrs = parse_attrs(m.group('attrs'), line_no=line_no, source_line=clean_line)
            blocks.append({
                'kind': 'quote',
                'content': content,
                'attributes': attrs,
                'loc': {'line': line_no}
            })
            continue
            
        # Table
        m_table = RX_TABLE.match(clean_line)
        if m_table:
            if RX_TABLE_SEPARATOR.match(clean_line):
                if blocks and blocks[-1]['kind'] == 'table':
                    blocks[-1]['alignments'] = _parse_table_alignments(clean_line)
                continue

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
            
            row_attrs = parse_attrs(m_table.group("attrs"), line_no=line_no, source_line=clean_line)
            if blocks and blocks[-1]['kind'] == 'table':
                blocks[-1]['content'].append(cells)
                if 'row_attributes' not in blocks[-1]:
                    blocks[-1]['row_attributes'] = [blocks[-1].get('attributes', {})]
                blocks[-1]['row_attributes'].append(row_attrs)
                if 'row_lines' in blocks[-1]:
                    blocks[-1]['row_lines'].append(line_no)
            else:
                attrs = parse_attrs(m_table.group("attrs"), line_no=line_no, source_line=clean_line)
                blocks.append({
                    'kind': 'table',
                    'content': [cells],
                    'attributes': attrs,
                    'row_attributes': [row_attrs],
                    'alignments': [],
                    'loc': {'line': line_no},
                    'row_lines': [line_no]
                })
            continue

        # Paragraph (Default)
        m_attrs = RX_ATTRS_BLOCK.search(clean_line)
        content_str = clean_line
        attrs = {}
        if m_attrs:
            try:
                potential_attrs = parse_attr_body(m_attrs.group("body"), line_no=line_no, source_line=clean_line)
                content_str = clean_line[:m_attrs.start()]
                attrs = potential_attrs
            except ValueError:
                pass
        
        if content_str.strip():
            content = parse_inline(content_str.strip())
            blocks.append({
                'kind': 'paragraph',
                'content': content,
                'attributes': attrs,
                'loc': {'line': line_no}
            })

    if state != 'NORMAL':
        raise StruxSyntaxError(f"Unexpected end of file in {state} state")
        
    return blocks

def parse(text, base_path="."):
    blocks = _parse_lines(text.split('\n'), context={}, base_path=base_path)
    return {'version': '1.0', 'blocks': blocks}
