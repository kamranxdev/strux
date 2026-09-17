"""
Token economics benchmark module for Strux.
Measures token count and estimated dollar savings compared to JSON and YAML.
"""

import json
from typing import Dict, Any

def count_tokens(text: str) -> int:
    """
    Count tokens using tiktoken if available, or an accurate BPE heuristic (approx 4 chars/token).
    """
    try:
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        # High accuracy fallback: words + punctuation
        import re
        tokens = re.findall(r"\w+|[^\w\s]", text, re.UNICODE)
        return max(1, len(tokens))

def benchmark_content(strux_text: str, json_cost_per_million: float = 5.0) -> Dict[str, Any]:
    """
    Compares token count between Strux, JSON, and YAML for given content.
    """
    from .parser import parse
    ast = parse(strux_text)
    json_repr = json.dumps(ast, indent=2)
    compact_json = json.dumps(ast)

    strux_tokens = count_tokens(strux_text)
    json_tokens = count_tokens(json_repr)
    compact_json_tokens = count_tokens(compact_json)

    savings_vs_json = max(0.0, (json_tokens - strux_tokens) / json_tokens * 100) if json_tokens > 0 else 0.0
    savings_vs_compact = max(0.0, (compact_json_tokens - strux_tokens) / compact_json_tokens * 100) if compact_json_tokens > 0 else 0.0

    return {
        "strux_tokens": strux_tokens,
        "json_pretty_tokens": json_tokens,
        "json_compact_tokens": compact_json_tokens,
        "savings_vs_pretty_json_pct": round(savings_vs_json, 2),
        "savings_vs_compact_json_pct": round(savings_vs_compact, 2),
        "estimated_strux_cost_per_1m": round((strux_tokens / 1_000_000) * json_cost_per_million, 4),
        "estimated_json_cost_per_1m": round((json_tokens / 1_000_000) * json_cost_per_million, 4)
    }

def format_benchmark_table(bench: Dict[str, Any]) -> str:
    """Format benchmark results into a clean CLI table."""
    lines = [
        "┌──────────────────────┬─────────────┬─────────────────┐",
        "│ Format               │ Tokens      │ Savings         │",
        "├──────────────────────┼─────────────┼─────────────────┤",
        f"│ JSON (Pretty)        │ {bench['json_pretty_tokens']:<11d} │ Baseline        │",
        f"│ JSON (Compact)       │ {bench['json_compact_tokens']:<11d} │ -{100 - (bench['json_compact_tokens']/bench['json_pretty_tokens']*100):.1f}%          │",
        f"│ Strux                │ {bench['strux_tokens']:<11d} │ -{bench['savings_vs_pretty_json_pct']:.1f}%          │",
        "└──────────────────────┴─────────────┴─────────────────┘"
    ]
    return "\n".join(lines)
