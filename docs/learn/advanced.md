# Advanced Features

Strux provides powerful pre-processing directives that enable modularity and dynamic content.

## Variables (`@def`)

Variables allow you to define reusable values that are substituted throughout the document *before* parsing occurs.

### Definition
Use `@def key: value` to define a variable.

```strux
@def version: 1.0.0
@def author: "Strux Team"
```

*   Definitions are **global** to the file scope.
*   Variable values undergo substitution too (eagar evaluation), so you can reference previously defined variables.

### Usage
Use `{{key}}` to insert the variable's value.

```strux
# Release {{version}}
> maintained by {{author}}
```

**Order of Operations**:
1.  Line is read.
2.  `@def` lines are processed and added to the context.
3.  `{{var}}` patterns are replaced with values from the context.
4.  The line is parsed into a block.

This means you can dynamically determine block types!

```strux
@def marker: #
{{marker}} Dynamic Header
```

## Imports (`@import`)

Transclusion allows you to split large documents into smaller, manageable files.

### Syntax
```strux
@import "path/to/file.strux"
```

*   **Path**: Relative to the current file.
*   **Behavior**: The content of the referenced file is read, parsed, and its blocks are inserted *in place* of the `@import` line.
*   **Recursive**: Imported files can import other files.

### Example

`header.strux`:
```strux
@meta author: "Alice"
# Main Document
```

`main.strux`:
```strux
@import "header.strux"
This is the body.
```

## Document Metadata (`@meta`)

Metadata lines define properties for the entire document. They generally appear at the top but can be placed anywhere.

```strux
@meta title: "Quarterly Report"
@meta date: "2024-10-01"
@meta status: draft
```

These are parsed into `meta` blocks. It is up to the consuming application to aggregate them.

## Tool Calls (`@tool`)

Tool calls are designed for LLM-Agent interactions. They represent an action taken by the model or an instruction to the system.

### Syntax
```strux
@tool <name> <args>
<body>
@endtool
```

*   **name**: The name of the function/tool to call (e.g., `execute_python`).
*   **args**: A string representation of arguments. Often a JSON-like object or key-value pairs, but strictly treated as a string by the parser.
*   **body**: The content/output of the tool.

### Example

```strux
@tool vector_search {query:"compliance policies 2024" k:5}
[match_1] Standard Operating Procedure v2.pdf (Score: 0.92)
[match_2] HR_Guidelines_2024.docx (Score: 0.88)
@endtool

Based on the retrieval results, I will consult the SOP. {step:reasoning}
```
