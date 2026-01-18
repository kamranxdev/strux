# Strux

**A professional-grade, strictly deterministic DSL for LLM I/O.**

Strux (formerly OmniML) is a domain-specific language designed to be the perfect bridge between human readability and machine parsability. It is built to serve as the standard input/output format for Large Language Models (LLMs) and Agentic workflows.

[![PyPI version](https://badge.fury.io/py/strux.svg)](https://badge.fury.io/py/strux)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## Why Strux?

The AI industry currently struggles with a dichotomy in data formats:

1.  **Markdown** is excellent for humans. It reads naturally and supports rich formatting. However, it is **terrible for machines**. Regular expressions are brittle, parsing is ambiguous (nested lists, loose specs), and extracting structured data (like confidence scores or citations) requires complex, error-prone heuristics.

2.  **JSON/XML** is excellent for machines. It is strictly structured and unambiguous. However, it is **terrible for humans and LLMs**. It has high token overhead (brackets, quotes), is hard to read for long texts, and is prone to syntax errors (forgotten closing braces) which break the entire generation.

**Strux combines the best of both worlds.**

### Key Advantages

*   **Human-Readable**: Looks and feels like Markdown. Headers are `#`, lists are `-`, code is `` ``` ``.
*   **Machine-Parseable**: Adheres to a Strict Deterministic Grammar (BNF). No guessing. Every line is an unambiguous block.
*   **Native Metadata**: First-class support for `attributes` on *any* element. Add `{cite:1 conf:0.95}` to a fact without breaking the flow.
*   **Streaming Friendly**: Line-oriented design means you can parse and process the stream line-by-line without waiting for a closing bracket.
*   **Agent-Ready**: Native syntax for Tool Calls (`@tool`) and Variables (`@def`), allowing agents to structure their thoughts and actions cleanly.

---

## Features

- **Strict Parsing**: One block per line. No ambiguity.
- **Attributes**: `{key:value}` notation for semantic tagging (e.g., citations, confidence, PII markers).
- **Tool Calls**: `@tool name {args} ... @endtool` constructs for agentic actions.
- **Variables**: `@def key: value` and `{{key}}` substitution for dynamic templating.
- **Imports**: `@import "path/to/file.strux"` for modular prompts and documents.
- **Efficiency**: Minimal token overhead compared to JSON.

## Quick Start

### Installation

```bash
pip install strux
```

### Writing Strux

Create a file named `analyst_report.strux`:

```strux
@meta type: "financial_report"
@meta date: "2024-Q3"
@def ticker: "NVDA"

# Equity Research: {{ticker}} {sector:"Technology" rating:"Buy"}

## Executive Summary
Strong datacenter demand continues to drive outperformance. {cite:1 sentiment:positive}
- Revenue grew 105% YoY to $35.1B. {cite:2 type:stat conf:1.0}
- Gross margins expanded to 75%. {cite:2 type:stat conf:1.0}

## Valuation
| Metric | 2024A | 2025E | {id:valuation_table}
| P/E    | 65x   | 45x   | {source:"Bloomberg"}
| EPS    | $1.20 | $2.45 | {confidence:0.9}

@tool get_competitor_analysis {ticker:"AMD" metrics:["revenue", "margin"]}
Analyzing AMD Q3 results for comparative benchmarking...
@endtool
```

### Parsing in Python

```python
import strux

with open("example.strux", "r") as f:
    document = strux.parse(f.read())

for block in document.blocks:
    print(block.type, block.attributes)
```

## Documentation

- **[Learning Center](docs/learn/README.md)**: Comprehensive guides and tutorials.
- **[Syntax Reference](docs/learn/syntax.md)**: Detailed grammar specifications.
- **[Advanced Features](docs/learn/advanced.md)**: Variables, Imports, and Tool Use.

---

## Contributing

Strux is open-source. We welcome contributions to the parser, validator, and ecosystem tools.
