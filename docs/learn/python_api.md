# Python API Reference

The `strux` Python package provides a comprehensive interface for parsing, validating, serializing, streaming, and bridging Strux documents.

---

## Core Functions

### `strux.parse(text: str, base_path: str = ".") -> dict`
Parses Strux source text into a structured AST.
* **Arguments**:
  * `text`: The raw Strux string.
  * `base_path`: Directory used to resolve relative `@import` paths with sandbox enforcement.
* **Returns**: An AST dictionary containing `"version": "1.0"` and `"blocks": [...]`. Each block includes `"kind"`, `"content"`, `"attributes"`, and `"loc": {"line": N}`.
* **Raises**: `StruxSyntaxError` with visual caret context on syntax failure.

### `strux.validate(ast: dict) -> bool`
Validates semantic constraints across the document AST:
* Unique `@meta` keys.
* Rectangular tables.
* Code blocks require languages; tool blocks require names.
* Mandatory `cite` or `url` for `type: fact`.
* Mandatory numeric `conf` (0.0–1.0) for `type: stat` (rejects booleans).
* Deep inspection of table `row_attributes`.
* **Raises**: `StruxValidationError` detailing the exact offending block and line.

---

## Presentation Transpilers

### `strux.ast_to_html(ast: dict) -> str`
Transpiles a Strux AST into clean, semantic HTML5. Automatically renders citations as badge tags (`<sup class="strux-cite" data-cite="1">[1]</sup>`) and confidence scores as percent tags.

### `strux.ast_to_markdown(ast: dict) -> str`
Transpiles a Strux AST into standard GitHub-Flavored CommonMark, generating table alignment rows (`|---|---|`) for universal compatibility.

### `strux.ast_to_strux(ast: dict) -> str`
Serializes an AST back into canonical Strux format with guaranteed roundtrip fidelity and lossless attribute retention.

---

## Enterprise Pydantic Bridge

### `strux.to_pydantic(doc: Union[str, dict], model_cls: Type[T]) -> T`
Extracts document structure, headers, paragraphs, lists, and citations into a typed Pydantic instance:

```python
from pydantic import BaseModel
from typing import List
import strux

class MarketReport(BaseModel):
    title: str
    summary: str
    items: List[str]
    citations: List[int]

report = strux.to_pydantic(strux_text, MarketReport)
```

### `strux.from_pydantic(instance: BaseModel) -> str`
Serializes a Pydantic model instance into an idiomatic Strux document.

---

## Streaming Engine

### `strux.StreamParser(base_path=".", max_depth=10)`
A line-oriented and event-driven streaming parser:

* `feed(chunk: str) -> List[dict]`: Feed text chunks and receive completed blocks.
* `feed_events(chunk: str) -> Generator[StreamEvent, None, None]`: Progressive event streaming:
  * `StreamEventType.BLOCK_START`: Emitted when entering a code block, tool call, or table.
  * `StreamEventType.DELTA`: Emitted with partial token strings as they stream in.
  * `StreamEventType.BLOCK_END`: Emitted when a block finishes parsing.
* `close() -> List[dict]`: Flushes remaining buffers and returns final blocks.

---

## Grammar-Constrained Decoding

### `strux.get_strux_gbnf() -> str`
Returns the complete GBNF (GGML BNF) grammar specification for Strux. Pass this directly to **llama.cpp**, **vLLM**, or **Outlines** to constrain the model's logits during generation.

---

## Token Economics & Benchmarking

### `strux.benchmark_content(strux_text: str) -> dict`
Compares token counts between Strux, Pretty JSON, and Compact JSON. Returns token counts and percentage savings.
