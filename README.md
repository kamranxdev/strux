# Strux

**A production-grade, strictly deterministic DSL for LLM I/O and Agentic Workflows.**

Strux is an open-source domain-specific language and compiler designed as the high-efficiency bridge between human readability and machine parsability. It serves as the standard input/output format for Large Language Models (LLMs) and Agentic runtimes, offering up to **71.5% token savings** over JSON while guaranteeing deterministic structure.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Versions](https://img.shields.io/badge/python-3.8+-blue.svg)](https://pypi.org/project/strux/)
[![Build Status](https://img.shields.io/badge/tests-100%25%20passed-brightgreen.svg)]()
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

---

## Why Strux?

Large Language Model I/O traditionally forces an architectural compromise:

1. **Markdown / Natural Language**:
   * *Pros*: Token efficient, natural for LLMs to generate.
   * *Cons*: Parsing is heuristic-based (regex fragility). No strict schema or typed attributes. Formatting hallucinations break downstream pipelines.
2. **JSON / YAML / XML**:
   * *Pros*: Deterministic parsing, strict schemas.
   * *Cons*: Massive token overhead (syntactic punctuation). Models struggle with long-context schema validity (e.g. unclosed braces at token limit). Unreadable for human-in-the-loop inspection.

### The Solution: Strux

Strux implements a **Strict Line-Oriented Deterministic Grammar**. It enforces rigorous structure without syntactic bloat:

| Feature | Markdown | JSON | Strux |
| :--- | :---: | :---: | :---: |
| **Human Readability** | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Machine Parsability** | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Token Efficiency** | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Metadata / Citations** | ❌ (None) | ✅ (Verbose) | ✅ (Native `{attrs}`) |
| **Streaming Support** | ❌ (Ambiguous) | ❌ (Wait for closing brace) | ✅ (Progressive events) |
| **Tool Calling** | ❌ (Ad-hoc) | ❌ (Verbose) | ✅ (First-class `@tool`) |
| **Constrained Decoding** | ❌ (Difficult) | ✅ (JSON Schema) | ✅ (Native GBNF) |

---

## Token Economics Benchmark

Running the built-in benchmark on typical financial and analytical reports:

```text
┌──────────────────────┬─────────────┬─────────────────┐
│ Format               │ Tokens      │ Savings         │
├──────────────────────┼─────────────┼─────────────────┤
│ JSON (Pretty)        │ 4,955       │ Baseline        │
│ JSON (Compact)       │ 3,569       │ -28.0%          │
│ Strux                │ 1,414       │ -71.5%          │
└──────────────────────┴─────────────┴─────────────────┘
```

---

## Quick Start

### Installation

```bash
pip install strux
```

### Writing Strux (`analyst_report.strux`)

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

---

## Python API

### 1. Parsing & Validation

```python
import strux

with open("analyst_report.strux", "r") as f:
    text = f.read()

# Parse into structured AST with line-number tracking
document = strux.parse(text)

# Validate citations, rectangular tables, and confidence scores
strux.validate(document)

for block in document["blocks"]:
    print(f"[{block['kind']}] on line {block['loc']['line']}: {block.get('attributes')}")
```

### 2. Pydantic Bridge (Drop-in Replacement for JSON Mode)

```python
from pydantic import BaseModel
from typing import List
import strux

class EquityReport(BaseModel):
    title: str
    summary: str
    items: List[str]
    citations: List[int]

# Directly extract typed Pydantic models from Strux text
report = strux.to_pydantic(text, EquityReport)
print(report.title)       # "Equity Research: NVDA"
print(report.citations)   # [1, 2, 2]

# Serialize Pydantic instance back to token-efficient Strux
strux_output = strux.from_pydantic(report)
```

### 3. Presentation Transpilers (HTML & Markdown)

```python
import strux

ast = strux.parse(text)

# Transpile to clean semantic HTML5 with citation badges
html_code = strux.ast_to_html(ast)

# Transpile to standard GitHub-Flavored CommonMark
markdown_code = strux.ast_to_markdown(ast)
```

### 4. Progressive Event-Driven Streaming

```python
from strux import StreamParser, StreamEventType

sp = StreamParser()

for chunk in llm_token_stream:
    for event in sp.feed_events(chunk):
        if event.event_type == StreamEventType.BLOCK_START:
            print(f"Starting block: {event.kind}")
        elif event.event_type == StreamEventType.DELTA:
            print(f"Token delta: {event.data}")
        elif event.event_type == StreamEventType.BLOCK_END:
            print(f"Finished block: {event.data}")
```

### 5. Grammar-Constrained Decoding (llama.cpp / vLLM / Outlines)

Mathematically eliminate formatting hallucinations by constraining logits at the token level:

```python
import strux

# Export GBNF grammar
gbnf_grammar = strux.get_strux_gbnf()

# Pass directly to llama.cpp, vLLM, or Ollama
# llm.generate(prompt, grammar=gbnf_grammar)
```

---

## CLI Tooling

Strux ships with a comprehensive developer CLI:

```bash
# Parse to JSON AST
strux parse report.strux --pretty

# Validate constraints & citations
strux validate report.strux

# Canonical auto-formatter
strux fmt report.strux -w

# Transpile to semantic HTML5
strux html report.strux -o report.html

# Transpile to CommonMark
strux md report.strux -o report.md

# Measure token savings vs JSON
strux benchmark report.strux

# Export GBNF grammar for local LLM inference
strux gbnf -o strux.gbnf

# Static analysis linter
strux lint report.strux
```

---

## Security & Sandboxing

Strux includes built-in security protections against adversarial LLM outputs:
* **Local File Inclusion (LFI) Guard**: `@import` is strictly restricted to `base_path`. Path traversals (`../`) escaping the workspace are blocked.
* **DoS & Recursion Prevention**: Circular `@import` loops are detected, and import recursion depth is capped at 10.
* **Macro Token Injection Guard**: `@def` variable interpolation sanitizes multiline characters, preventing variable injection from forging unauthorized `@tool` blocks or code fences.

---

## Documentation

- **[Syntax Reference](docs/learn/syntax.md)**: Grammar specifications, attributes, and typography.
- **[Python API Reference](docs/learn/python_api.md)**: Detailed Python SDK documentation.
- **[Advanced Features](docs/learn/advanced.md)**: Variables, Imports, and Tool Calls.
- **[LLM System Prompts](docs/llm_instructions.md)**: Few-shot prompts and instructions for LLMs.

---

## License

Strux is open-source software licensed under the [MIT License](LICENSE).
