import pytest
from strux import benchmark_content, count_tokens
from strux.benchmark import format_benchmark_table

def test_count_tokens():
    text = "Hello world! This is a test of token counting."
    tokens = count_tokens(text)
    assert tokens > 0

def test_benchmark_content():
    strux_doc = """# Financial Overview
- Revenue was $100M
- Costs were $50M
| Metric | Value |
| Profit | $50M |"""

    bench = benchmark_content(strux_doc)
    assert bench['strux_tokens'] > 0
    assert bench['json_pretty_tokens'] > bench['strux_tokens']
    assert bench['savings_vs_pretty_json_pct'] > 0.0

    table_str = format_benchmark_table(bench)
    assert "JSON (Pretty)" in table_str
    assert "Strux" in table_str
