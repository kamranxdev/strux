def validate(ast):
    """
    Validates the AST against strict Strux constraints.
    Returns True if valid, raises ValueError if invalid.
    """
    if ast.get('version') != '1.0':
        raise ValueError("Unsupported Strux version")

    meta_keys = set()

    blocks = ast.get('blocks', [])
    for i, block in enumerate(blocks):
        kind = block.get('kind')
        attrs = block.get('attributes', {})
        content = block.get('content')

        # Check Meta Key Uniqueness
        if kind == 'meta':
             key = attrs.get('key')
             if key in meta_keys:
                 raise ValueError(f"Duplicate meta key '{key}' found at block {i}.")
             meta_keys.add(key)

        # Check Tool Arguments
        if kind == 'tool':
            args = block.get('args')
            # args can be empty string if tool takes no args, that might be valid.
            # But let's check if name is present (parser should ensure name).
            if not block.get('name'):
                raise ValueError(f"Tool block {i} missing name.")

        # Check Code Language
        if kind == 'code':
            lang = block.get('language')
            if not lang:
                raise ValueError(f"Code block {i} missing language identifier.")

        # Check Table Rectangularity
        if kind == 'table':
            rows = content
            if not rows:
                continue 
            width = len(rows[0])
            for ridx, row in enumerate(rows):
                if len(row) != width:
                    raise ValueError(f"Table at block {i} is not rectangular. Row {ridx} has {len(row)} cells, expected {width}.")

        # Check Mandatory Attributes for type 'fact'
        if attrs.get('type') == 'fact':
            if 'cite' not in attrs and 'url' not in attrs:
                raise ValueError(f"Block {i} (fact) is missing mandatory 'cite' or 'url' attribute.")

        # Check Mandatory Attributes for type 'stat'
        if attrs.get('type') == 'stat':
            if 'conf' not in attrs:
                raise ValueError(f"Block {i} (stat) is missing mandatory 'conf' attribute.")

        # Check Citation Format
        if 'cite' in attrs:
            if not attrs['cite'].isdigit(): # Strict N
                raise ValueError(f"Block {i} has invalid citation format: {attrs['cite']}. Must be integer.")

        # Check Confidence Format
        if 'conf' in attrs:
             try:
                 val = float(attrs['conf'])
                 if not (0.0 <= val <= 1.0):
                     raise ValueError
             except ValueError:
                 raise ValueError(f"Block {i} has invalid confidence: {attrs['conf']}. Must be 0.0-1.0.")
    return True
