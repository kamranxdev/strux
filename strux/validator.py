from .errors import StruxValidationError

def _validate_attr_constraints(attrs, location_desc, line_no=None):
    """Helper to validate citation and confidence constraints on an attribute dict."""
    if not attrs:
        return

    # Check Mandatory Attributes for type 'fact'
    if attrs.get('type') == 'fact':
        if 'cite' not in attrs and 'url' not in attrs:
            raise StruxValidationError(f"{location_desc} (fact) is missing mandatory 'cite' or 'url' attribute.", line=line_no)

    # Check Mandatory Attributes for type 'stat'
    if attrs.get('type') == 'stat':
        if 'conf' not in attrs:
            raise StruxValidationError(f"{location_desc} (stat) is missing mandatory 'conf' attribute.", line=line_no)

    # Check Citation Format (supports integer numbers or digit strings)
    if 'cite' in attrs:
        val = attrs['cite']
        is_valid = False
        if isinstance(val, int) and not isinstance(val, bool):
            is_valid = val >= 0
        elif isinstance(val, str):
            is_valid = val.isdigit()
        if not is_valid:
            raise StruxValidationError(f"{location_desc} has invalid citation format: {val}. Must be integer.", line=line_no)

    # Check Confidence Format (strictly numeric 0.0 - 1.0, not boolean)
    if 'conf' in attrs:
        val = attrs['conf']
        if isinstance(val, bool):
            raise StruxValidationError(f"{location_desc} has invalid confidence: {val}. Must be 0.0-1.0.", line=line_no)
        try:
            num = float(val)
            if not (0.0 <= num <= 1.0):
                raise ValueError
        except (ValueError, TypeError):
            raise StruxValidationError(f"{location_desc} has invalid confidence: {val}. Must be 0.0-1.0.", line=line_no)


def validate(ast):
    """
    Validates the AST against strict Strux constraints.
    Returns True if valid, raises StruxValidationError if invalid.
    """
    if not isinstance(ast, dict) or ast.get('version') != '1.0':
        raise StruxValidationError("Unsupported Strux version")

    meta_keys = set()
    blocks = ast.get('blocks', [])

    for i, block in enumerate(blocks):
        kind = block.get('kind')
        attrs = block.get('attributes', {})
        content = block.get('content')
        line_no = block.get('loc', {}).get('line')

        # Check Meta Key Uniqueness
        if kind == 'meta':
            key = attrs.get('key')
            if key in meta_keys:
                raise StruxValidationError(f"Duplicate meta key '{key}' found at block {i}.", line=line_no)
            meta_keys.add(key)

        # Check Tool Arguments
        if kind == 'tool':
            if not block.get('name'):
                raise StruxValidationError(f"Tool block {i} missing name.", line=line_no)

        # Check Code Language
        if kind == 'code':
            lang = block.get('language')
            if not lang:
                raise StruxValidationError(f"Code block {i} missing language identifier.", line=line_no)

        # Check Table Rectangularity & Row Attributes
        if kind == 'table':
            rows = content
            if rows:
                width = len(rows[0])
                for ridx, row in enumerate(rows):
                    if len(row) != width:
                        row_line = block.get('row_lines', [])[ridx] if block.get('row_lines') and ridx < len(block['row_lines']) else line_no
                        raise StruxValidationError(f"Table at block {i} is not rectangular. Row {ridx} has {len(row)} cells, expected {width}.", line=row_line)

            # Validate row-level attributes
            row_attrs_list = block.get('row_attributes', [])
            row_lines = block.get('row_lines', [])
            for ridx, r_attrs in enumerate(row_attrs_list):
                r_line = row_lines[ridx] if ridx < len(row_lines) else line_no
                _validate_attr_constraints(r_attrs, f"Table at block {i}, row {ridx}", line_no=r_line)

        # Validate block-level attributes
        _validate_attr_constraints(attrs, f"Block {i}", line_no=line_no)

    return True
