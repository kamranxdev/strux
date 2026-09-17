# Core Syntax Reference

This guide provides a comprehensive reference for the Strux language syntax. Strux is designed to provide the natural reading and writing feel of Markdown while enforcing strict, deterministic machine-parsability and typed metadata.

---

## General Rules

1. **Strict Line Orientation**: Every block element is determined by the start of its line.
2. **One Block Per Line**: No complex lookahead or lookbehind is needed.
3. **Flat Hierarchy**: Keep document blocks flat and structured; attributes supply semantic metadata.
4. **Whitespace Resilient**: Empty lines are ignored; trailing spaces are automatically trimmed.

---

## Block Types

### 1. Headers
Headers use `#` through `######` followed by a space. The parser records `level` (1 to 6) in the AST.

```strux
# Document Title {id:main}
## Section Title {category:"summary"}
### Subsection {class:muted}
```

* **Kind**: `header`
* **AST Properties**: `content` (inline array), `level` (1-6), `attributes` (dict), `loc` (line info).

### 2. Lists
Lists support unordered bullets (`-`, `*`, `+`) as well as numbered markers (`1.`). Indentation is supported.

```strux
- Item one
  - Sub-item with indentation
* Asterisk bullet
+ Plus bullet
1. Numbered item {checked:true}
```

* **Kind**: `list_item`
* **Attributes**: Supported trailing the line.

### 3. Quotes
Blockquotes use the `>` symbol.

```strux
> "The green transition is an industrial revolution." {source:"Economist A" cite:7}
```

* **Kind**: `quote`
* **Attributes**: Supported.

### 4. Code Blocks
Code blocks are fenced with 3 or more backticks (```` ``` ````) or tildes (`~~~`). An optional language identifier can be placed immediately after the fence or separated by a space. Nested code blocks can be enclosed with 4-backtick fences.

```strux
```python
def hello():
    print("Hello World")
```
```

Nested code example:
````strux
````markdown
```python
def inner(): pass
```
````
````

* **Kind**: `code`
* **AST Properties**: `language`, `content`, `loc`.

### 5. Tables
Tables use the pipe `|` character. Escaping pipes within cells is done with `\|`.
Standard markdown alignment lines (e.g. `| :--- | :--- |`) are automatically detected and filtered out. Every other pipe-delimited line is treated as a data row. Attributes trailing any row are attached as row-level metadata.

```strux
| Metric | 2024A | 2025E | {id:valuation_table}
| P/E    | 65x   | 45x   | {source:"Bloomberg"}
| EPS    | $1.20 | $2.45 | {confidence:0.9}
```

* **Kind**: `table`
* **AST Properties**: `content` (list of rows), `row_attributes` (list of row metadata dicts), `attributes` (table-level metadata).

### 6. Paragraphs
Any line that does not match another block type is treated as a paragraph.

```strux
This is a standard paragraph of text.
Attributes can be attached at the end. {lang:en cite:1}
```

* **Kind**: `paragraph`

### 7. Tool Calls
Tool calls are native multi-line blocks used for agentic actions. Arguments are automatically parsed into structured dictionaries.

```strux
@tool get_competitor_analysis {ticker:"AMD" metrics:["revenue", "margin"]}
Analyzing AMD Q3 results for comparative benchmarking...
@endtool
```

* **Kind**: `tool`
* **AST Properties**: `name`, `args` (raw string), `parsed_args` (structured dict), `content` (body).

---

## Attributes

Attributes attach typed semantic metadata to any block or table row.

**Syntax**: `{key:value key2:"quoted value" key3:'single' key4:123}`

### Syntax Rules:
* **Keys**: Alphanumeric `[a-zA-Z0-9_]+`.
* **Colons**: Whitespace after the colon is allowed: `{key: "value"}` and `{key:"value"}` are both valid.
* **Separators**: Attributes can be separated by spaces or commas: `{cite: 1, conf: 0.95}`.
* **Values**:
  * **Unquoted**: Alphanumeric and symbols `_:./-`. Example: `{id:123 version:1.0 status:active}`.
  * **Quoted**: Double quotes (`"..."`) or single quotes (`'...'`). Escaping (`\"`, `\'`) is supported.
* **Placement**: Placed at the end of the line. Trailing line whitespace is safely ignored.

---

## Inline Typography

Inline text supports standard formatting:
* **Bold**: `*bold*` or `**bold**`
* **Italic**: `_italic_`
* **Code**: `` `code` ``
* **Inline Math**: `$E=mc^2$` (Dollar signs followed by numerals such as `$35.1B` or `$1.20` are preserved as literal currency)
* **Block Math**: `$$ \sum_{i=1}^n x_i $$`
* **Links**: `[Title](https://example.com)`
* **Images**: `![Alt](image.png)`
