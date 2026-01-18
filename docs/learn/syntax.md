# Core Syntax Reference

This guide provides a comprehensive reference for the Strux language syntax. Strux is designed to be a strict subset of Markdown's visual style, but with enhanced machine-readability constraints.

## General Rules

1.  **Strict Line Orientation**: Every block element must be on its own line.
2.  **One Block Per Line**: You cannot mix headers and lists on the same line (obviously), but specific to Strux, you cannot lookahead or lookbehind. The parser determines the block type solely from the start of the line.
3.  **No Nesting**: Strux does not support nested lists or complex HTML nesting. Keep your document flat and structured.
4.  **Whitespace**: Empty lines are ignored.

## Block Types

### 1. Headers
Headers use the `#` symbol. They must be followed by a space.

```strux
# Document Title {id:main}
## Section Title
### Subsection {class:muted}
```

*   **Kind**: `header`
*   **Attributes**: Supported

### 2. Lists
Unordered lists use the `-` symbol. Ordered lists are not implicitly supported by the syntax (you can use number literals in text, but the parser treats `-` as the list marker).

```strux
- Item one
- Item two {checked:true}
- Item three {priority:high}
```

*   **Kind**: `list_item`
*   **Attributes**: Supported

### 3. Quotes
Blockquotes use the `>` symbol.

```strux
> This is a quote. {source:"Hamlet"}
> To be or not to be.
```

*   **Kind**: `quote`
*   **Attributes**: Supported

### 4. Code Blocks
Code blocks are fenced with triple backticks ` ``` `. You **must** specify a language identifier.

    ```python
    def hello():
        print("Hello World")
    ```

*   **Kind**: `code`
*   **Attributes**: Not supported on the fence line itself (planned for v1.1).

### 5. Tables
Tables use the pipe `|` character. Unlike Markdown, **row alignment lines (e.g. `|---|`) are NOT used**. Every line starting with `|` is a data row. Use attributes to designate a header row if needed.

```strux
| Name | Role | {type:header}
| Alice | Admin |
| Bob | User |
```

Escaping pipes within cells is done with `\|`.

*   **Kind**: `table`
*   **Attributes**: Supported (applied to the row). If multiple consecutive table rows exist, they are grouped into a single table block.

### 6. Paragraphs
Any line that does not match another block type is a paragraph.

```strux
This is a standard paragraph of text.
Attributes can be added at the end. {lang:en}
```

*   **Kind**: `paragraph`
*   **Attributes**: Supported

### 7. Tool Calls
Tool calls are native multi-line blocks used for agentic workflows.

```strux
@tool query_database {sql:"SELECT * FROM users WHERE active=1" db:"prod_replica"}
Fetched 1420 active users.
Execution time: 45ms
@endtool
```

*   **Kind**: `tool`
*   **Attributes**: The `{args}` in `@tool name {args}` are parsed as tool arguments, not standard attributes.

## Attributes

Attributes are the powerhouse of Strux. They allow you to attach structured metadata to any block.

**Syntax**: `{key:value key2:"quoted value"}` at the very end of the line.

### Rules:
*   **Keys**: Alphanumeric `[a-zA-Z0-9_]+`.
*   **Values**:
    *   **Unquoted**: Alphanumeric + symbols `_:./-`. Example: `{id:123 version:1.0 status:active}`.
    *   **Quoted**: Double quotes required for strings with spaces or special characters. Escaping `\"` is supported. Example: `{msg:"Hello \"World\""}`.
*   **Placement**: Must be the *last* content on the line.

### Examples:

```strux
# Analysis {conf:0.98 source:internal}
The market is bullish. {cite:1 sentiment:positive}
```

## Escaping

To use special characters literally, you may need to escape them:
*   In table cells, escape `|` as `\|`.
*   In quoted attribute values, escape `"` as `\"`.
*   In text, `\` is generally preserved unless involved in the above.
