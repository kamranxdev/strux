import json

def ast_to_json(ast):
    return json.dumps(ast, indent=2)

def json_to_ast(json_str):
    return json.loads(json_str)

def escape_value(val):
    val = str(val)
    if ' ' in val or '"' in val:
        escaped = val.replace('"', '\\"')
        return f'"{escaped}"'
    return val

def format_attrs(attrs):
    if not attrs:
        return ""
    items = []
    for k, v in attrs.items():
        if k == 'key': continue # Handled by meta
        items.append(f"{k}:{escape_value(v)}")
    return f" {{{' '.join(items)}}}"

def render_inline(content):
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return str(content)
        
    parts = []
    for node in content:
        if isinstance(node, str):
            parts.append(node)
            continue
            
        kind = node.get('kind')
        text = node.get('text', '')
        
        if kind == 'text':
            parts.append(text)
        elif kind == 'bold':
            inner = render_inline(node.get('content', []))
            parts.append(f"*{inner}*")
        elif kind == 'italic':
            inner = render_inline(node.get('content', []))
            parts.append(f"_{inner}_")
        elif kind == 'code':
            parts.append(f"`{text}`")
        elif kind == 'link':
            inner = render_inline(node.get('content', []))
            url = node.get('url', '')
            parts.append(f"[{inner}]({url})")
        elif kind == 'image':
            url = node.get('url', '')
            parts.append(f"![{text}]({url})")
        elif kind == 'math':
            if node.get('display'):
                parts.append(f"$${text}$$")
            else:
                parts.append(f"${text}$")
            
    return "".join(parts)

def ast_to_strux(ast):
    lines = []
    
    for block in ast.get('blocks', []):
        kind = block['kind']
        content = block['content']
        attrs = block.get('attributes', {})

        if kind == 'meta':
            key = attrs.get('key', 'UNKNOWN')
            lines.append(f"@meta {key}:{content}")
        
        elif kind == 'header':
            lines.append(f"# {render_inline(content)}{format_attrs(attrs)}")
            
        elif kind == 'list_item':
            lines.append(f"- {render_inline(content)}{format_attrs(attrs)}")
            
        elif kind == 'quote':
            lines.append(f"> {render_inline(content)}{format_attrs(attrs)}")
            
        elif kind == 'paragraph':
            lines.append(f"{render_inline(content)}{format_attrs(attrs)}")
            
        elif kind == 'code':
            lang = block.get('language', 'text')
            lines.append(f"``` {lang}")
            lines.append(content)
            lines.append("```")
            
        elif kind == 'tool':
            name = block.get('name', 'UNKNOWN')
            args = block.get('args', '')
            lines.append(f"@tool {name} {args}")
            lines.append(content)
            lines.append("@endtool")
            
        elif kind == 'table':
            attr_str = format_attrs(attrs)
            for i, row in enumerate(content):
                # Escape pipe in cell content
                safe_row = [c.replace("|", "\\|") for c in row]
                row_str = "|" + "|".join(safe_row) + "|"
                if i == 0:
                    row_str += attr_str
                lines.append(row_str)
                
    return "\n".join(lines)
