# Python API Reference

The `strux` Python package provides a simple interface for parsing Strux documents.

## Installation

```bash
pip install strux
```

(Note: Ensure you are in the directory containing the `strux` package or have it installed in your environment).

## Core Functions

### `strux.parse(text, base_path=".")`

Parses a string of Strux text into a structured document object.

**Arguments:**
*   `text` (str): The Strux source text to parse.
*   `base_path` (str, optional): The base path used for resolving relative `@import` paths. Defaults to the current working directory `"."`.

**Returns:**
*   `dict`: A dictionary representing the parsed document.
    *   `version` (str): parser version.
    *   `blocks` (list): A list of block dictionaries.

**Raises:**
*   `ValueError`: If syntax errors are encountered (e.g. unclosed quotes, invalid attributes).

## Data Model

The returned `blocks` list contains dictionaries representing each parsed element.

### Block Structure

Every block has at least:
*   `kind` (str): The type of block.
*   `attributes` (dict): Key-value pairs of attributes.

Specific block kinds have additional fields:

#### `header`
*   `content` (str): The header text.

#### `paragraph`
*   `content` (str): The paragraph text.

#### `list_item`
*   `content` (str): The item text.

#### `quote`
*   `content` (str): The quote text.

#### `code`
*   `language` (str): The language identifier.
*   `content` (str): The code content (multi-line).

#### `tool`
*   `name` (str): Tool name.
*   `args` (str): Tool arguments.
*   `content` (str): Tool body/output.

#### `table`
*   `content` (list of list of strings): Rows and cells. `[['Row1Cell1', 'Row1Cell2'], ['Row2Cell1', 'Row2Cell2']]`.

#### `meta`
*   `content` (str): The value of the metadata.
*   `attributes`: Contains `{'key': 'meta_key'}`.

### Example

```python
import strux

source = """
# Equity Research: NVDA {rating:"Buy"}
- Revenue Growth: +12% {period:"Q3" type:stat}
"""

doc = strux.parse(source)

for block in doc['blocks']:
    if block['kind'] == 'header':
        print(f"Report for: {block['content']}")
        print(f"Rating: {block['attributes'].get('rating')}")
    
    if block['kind'] == 'list_item':
        attrs = block['attributes']
        if attrs.get('type') == 'stat':
             print(f"Stat: {block['content']} ({attrs.get('period')})")
```
