import json
import html

def ast_to_json(ast):
    return json.dumps(ast, indent=2)

def json_to_ast(json_str):
    return json.loads(json_str)

def escape_value(val):
    if isinstance(val, list):
        return json.dumps(val)
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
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
            level = block.get('level', 1)
            hashes = '#' * level
            lines.append(f"{hashes} {render_inline(content)}{format_attrs(attrs)}")
            
        elif kind == 'list_item':
            indent = " " * block.get('indent', 0)
            marker = block.get('marker', '-')
            lines.append(f"{indent}{marker} {render_inline(content)}{format_attrs(attrs)}")
            
        elif kind == 'quote':
            lines.append(f"> {render_inline(content)}{format_attrs(attrs)}")
            
        elif kind == 'paragraph':
            lines.append(f"{render_inline(content)}{format_attrs(attrs)}")
            
        elif kind == 'code':
            lang = block.get('language', 'text')
            fence = block.get('fence', '```')
            if lang and lang != 'text':
                lines.append(f"{fence}{lang}")
            else:
                lines.append(fence)
            lines.append(content)
            lines.append(fence)
            
        elif kind == 'tool':
            name = block.get('name', 'UNKNOWN')
            args = block.get('args', '')
            if args:
                lines.append(f"@tool {name} {args}")
            else:
                lines.append(f"@tool {name}")
            lines.append(content)
            lines.append("@endtool")
            
        elif kind == 'table':
            row_attrs_list = block.get('row_attributes', [])
            table_attrs = block.get('attributes', {})
            for i, row in enumerate(content):
                safe_row = [f" {c.replace('|', r'\|').strip()} " for c in row]
                row_str = "|" + "|".join(safe_row) + "|"
                r_attrs = row_attrs_list[i] if i < len(row_attrs_list) else (table_attrs if i == 0 else {})
                if r_attrs:
                    row_str += format_attrs(r_attrs)
                lines.append(row_str)
                
    return "\n".join(lines)


# --- HTML & CommonMark Presentation Transpilers ---

def render_inline_html(content):
    if isinstance(content, str):
        return html.escape(content)
    if not isinstance(content, list):
        return html.escape(str(content))

    parts = []
    for node in content:
        if isinstance(node, str):
            parts.append(html.escape(node))
            continue

        kind = node.get('kind')
        text = node.get('text', '')

        if kind == 'text':
            parts.append(html.escape(text))
        elif kind == 'bold':
            inner = render_inline_html(node.get('content', []))
            parts.append(f"<strong>{inner}</strong>")
        elif kind == 'italic':
            inner = render_inline_html(node.get('content', []))
            parts.append(f"<em>{inner}</em>")
        elif kind == 'code':
            parts.append(f"<code>{html.escape(text)}</code>")
        elif kind == 'link':
            inner = render_inline_html(node.get('content', []))
            url = html.escape(node.get('url', ''))
            parts.append(f'<a href="{url}">{inner}</a>')
        elif kind == 'image':
            url = html.escape(node.get('url', ''))
            alt = html.escape(node.get('text', ''))
            parts.append(f'<img src="{url}" alt="{alt}" />')
        elif kind == 'math':
            if node.get('display'):
                parts.append(f'<div class="math-block">\\[{html.escape(text)}\\]</div>')
            else:
                parts.append(f'<span class="math-inline">\\({html.escape(text)}\\)</span>')

    return "".join(parts)

def _html_attr_badges(attrs):
    badges = []
    if 'cite' in attrs:
        cite_val = html.escape(str(attrs['cite']))
        badges.append(f'<sup class="strux-cite" data-cite="{cite_val}">[{cite_val}]</sup>')
    if 'conf' in attrs:
        try:
            pct = int(float(attrs['conf']) * 100)
            badges.append(f'<span class="strux-conf" title="Confidence: {pct}%">({pct}%)</span>')
        except (ValueError, TypeError):
            pass
    return " " + "".join(badges) if badges else ""

def ast_to_html(ast, standalone=False, title="Strux Document"):
    """Transpile a Strux AST into clean, semantic HTML5, with optional standalone mode."""
    from .parser import parse_inline

    output = []
    blocks = ast.get('blocks', [])
    in_list = False
    current_list_tag = "ul"

    for block in blocks:
        kind = block.get('kind')
        content = block.get('content')
        attrs = block.get('attributes', {})
        badges = _html_attr_badges(attrs)

        # Handle list transitions
        if in_list and (kind != 'list_item' or (block.get('ordered') and current_list_tag != 'ol') or (not block.get('ordered') and current_list_tag != 'ul')):
            output.append(f"</{current_list_tag}>")
            in_list = False

        if kind == 'header':
            lvl = max(1, min(6, block.get('level', 1)))
            elem_id = f' id="{html.escape(str(attrs["id"]))}"' if 'id' in attrs else ''
            output.append(f'<h{lvl}{elem_id}>{render_inline_html(content)}{badges}</h{lvl}>')

        elif kind == 'paragraph':
            output.append(f'<p>{render_inline_html(content)}{badges}</p>')

        elif kind == 'list_item':
            list_tag = "ol" if block.get('ordered') else "ul"
            if not in_list:
                output.append(f"<{list_tag}>")
                in_list = True
                current_list_tag = list_tag
            output.append(f'  <li>{render_inline_html(content)}{badges}</li>')

        elif kind == 'quote':
            output.append(f'<blockquote><p>{render_inline_html(content)}{badges}</p></blockquote>')

        elif kind == 'code':
            lang = html.escape(block.get('language', 'text'))
            raw_code = html.escape(content if isinstance(content, str) else str(content))
            output.append(f'<pre><code class="language-{lang}">{raw_code}</code></pre>')

        elif kind == 'tool':
            name = html.escape(block.get('name', 'tool'))
            args = html.escape(block.get('args', ''))
            body = html.escape(content if isinstance(content, str) else str(content))
            output.append(f'<div class="strux-tool" data-tool="{name}" data-args="{args}"><div class="tool-body">{body}</div></div>')

        elif kind == 'table':
            rows = content if isinstance(content, list) else []
            alignments = block.get('alignments', [])
            if rows:
                output.append("<table>")
                # First row as thead
                output.append("  <thead>")
                th_cells = []
                for c_idx, c in enumerate(rows[0]):
                    c_rendered = render_inline_html(parse_inline(c))
                    if alignments and c_idx < len(alignments):
                        align = alignments[c_idx]
                        th_cells.append(f'<th style="text-align: {align};">{c_rendered}</th>')
                    else:
                        th_cells.append(f'<th>{c_rendered}</th>')
                output.append("    <tr>" + "".join(th_cells) + "</tr>")
                output.append("  </thead>")
                if len(rows) > 1:
                    output.append("  <tbody>")
                    for r in rows[1:]:
                        td_cells = []
                        for c_idx, c in enumerate(r):
                            c_rendered = render_inline_html(parse_inline(c))
                            if alignments and c_idx < len(alignments):
                                align = alignments[c_idx]
                                td_cells.append(f'<td style="text-align: {align};">{c_rendered}</td>')
                            else:
                                td_cells.append(f'<td>{c_rendered}</td>')
                        output.append("    <tr>" + "".join(td_cells) + "</tr>")
                    output.append("  </tbody>")
                output.append("</table>")

    if in_list:
        output.append(f"</{current_list_tag}>")

    body_html = "\n".join(output)
    if not standalone:
        return body_html

    # Standalone HTML5 Document
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/katex.min.css">
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/katex.min.js"></script>
  <style>
    :root {{
      --bg: #ffffff;
      --text: #1a1a1a;
      --border: #e1e4e8;
      --code-bg: #f6f8fa;
      --accent: #0969da;
      --badge-bg: #eef3fb;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #0d1117;
        --text: #c9d1d9;
        --border: #30363d;
        --code-bg: #161b22;
        --accent: #58a6ff;
        --badge-bg: #1f293d;
      }}
    }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      line-height: 1.6;
      color: var(--text);
      background-color: var(--bg);
      max-width: 860px;
      margin: 40px auto;
      padding: 0 20px;
    }}
    table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
    th, td {{ border: 1px solid var(--border); padding: 8px 12px; }}
    th {{ background: var(--code-bg); }}
    pre {{ background: var(--code-bg); padding: 16px; border-radius: 6px; overflow-x: auto; }}
    blockquote {{ border-left: 4px solid var(--accent); margin: 0; padding-left: 16px; color: #6e7781; }}
    .strux-cite {{ color: var(--accent); font-weight: 600; text-decoration: none; }}
    .strux-conf {{ color: #2da44e; font-size: 0.85em; font-weight: 600; }}
    .strux-tool {{ border: 1px solid var(--border); border-radius: 6px; padding: 12px; margin: 16px 0; background: var(--code-bg); }}
  </style>
</head>
<body>
{body_html}
</body>
</html>"""


def ast_to_markdown(ast):
    """Transpile a Strux AST into standard GitHub Flavored CommonMark."""
    lines = []
    blocks = ast.get('blocks', [])

    for block in blocks:
        kind = block.get('kind')
        content = block.get('content')
        attrs = block.get('attributes', {})

        cite_str = f" [{attrs['cite']}]" if 'cite' in attrs else ""

        if kind == 'header':
            lvl = block.get('level', 1)
            lines.append(f"{'#' * lvl} {render_inline(content)}{cite_str}")
            lines.append("")

        elif kind == 'paragraph':
            lines.append(f"{render_inline(content)}{cite_str}")
            lines.append("")

        elif kind == 'list_item':
            if block.get('ordered'):
                idx = block.get('index', 1)
                lines.append(f"{idx}. {render_inline(content)}{cite_str}")
            else:
                lines.append(f"- {render_inline(content)}{cite_str}")

        elif kind == 'quote':
            lines.append(f"> {render_inline(content)}{cite_str}")
            lines.append("")

        elif kind == 'code':
            lang = block.get('language', '')
            lines.append(f"```{lang}")
            lines.append(content if isinstance(content, str) else "")
            lines.append("```")
            lines.append("")

        elif kind == 'table':
            rows = content if isinstance(content, list) else []
            alignments = block.get('alignments', [])
            if rows:
                # Row 0
                lines.append("| " + " | ".join(rows[0]) + " |")
                # Separator with alignment indicators
                sep_cells = []
                for ci in range(len(rows[0])):
                    if alignments and ci < len(alignments):
                        al = alignments[ci]
                        if al == 'center':
                            sep_cells.append(":---:")
                        elif al == 'right':
                            sep_cells.append("---:")
                        else:
                            sep_cells.append(":---")
                    else:
                        sep_cells.append("---")
                lines.append("| " + " | ".join(sep_cells) + " |")
                for r in rows[1:]:
                    lines.append("| " + " | ".join(r) + " |")
                lines.append("")

        elif kind == 'tool':
            name = block.get('name', '')
            args = block.get('args', '')
            lines.append(f"> **Tool Call: `{name}`** `{args}`")
            lines.append(f"> {content}")
            lines.append("")

    return "\n".join(lines).strip()
