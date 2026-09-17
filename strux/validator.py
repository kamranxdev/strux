from typing import NamedTuple, List, Optional, Any, Dict
from .errors import StruxValidationError

class LintIssue(NamedTuple):
    severity: str  # 'error', 'warning', 'info'
    rule: str
    message: str
    line: Optional[int] = 1
    col: Optional[int] = 1

    @property
    def code(self) -> str:
        return self.rule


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


def validate(ast, check_hierarchy=False):
    """
    Validates the AST against strict Strux constraints.
    Returns True if valid, raises StruxValidationError if invalid.
    """
    if not isinstance(ast, dict) or ast.get('version') != '1.0':
        raise StruxValidationError("Unsupported Strux version")

    meta_keys = set()
    blocks = ast.get('blocks', [])
    last_heading_level = 0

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

        # Check Heading Hierarchy
        if kind == 'header':
            level = block.get('level', 1)
            if check_hierarchy and last_heading_level > 0 and level > last_heading_level + 1:
                raise StruxValidationError(f"Heading level skipped: jumped from H{last_heading_level} to H{level} at block {i}.", line=line_no)
            last_heading_level = level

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


def lint_document(ast_or_text, base_path=".") -> List[LintIssue]:
    """
    Performs comprehensive static analysis and linting on a Strux document or AST.
    Returns a list of LintIssue objects categorized by severity (error, warning, info).
    """
    from .parser import parse

    issues: List[LintIssue] = []

    if isinstance(ast_or_text, str):
        try:
            ast = parse(ast_or_text, base_path=base_path)
        except Exception as e:
            line = getattr(e, 'line', 1)
            col = getattr(e, 'col', 1)
            issues.append(LintIssue('error', 'E001', str(e), line=line, col=col))
            return issues
    elif isinstance(ast_or_text, dict):
        ast = ast_or_text
    else:
        issues.append(LintIssue('error', 'E000', "Invalid input type for linter", 1, 1))
        return issues

    # 1. Semantic Validation
    try:
        validate(ast)
    except StruxValidationError as ve:
        issues.append(LintIssue('error', 'E002', str(ve.message), line=ve.line or 1, col=1))

    blocks = ast.get('blocks', [])
    last_heading_level = 0
    all_citations = set()
    defined_refs = set()

    # Collect declared citation references from meta (e.g., ref_1, cite_1)
    for b in blocks:
        if b.get('kind') == 'meta':
            k = b.get('attributes', {}).get('key', '')
            if k.startswith(('ref_', 'cite_')):
                ref_id = k.split('_', 1)[1]
                defined_refs.add(ref_id)

    for i, block in enumerate(blocks):
        kind = block.get('kind')
        attrs = block.get('attributes', {})
        content = block.get('content')
        line = block.get('loc', {}).get('line', 1)

        # Check citation referential integrity
        if 'cite' in attrs:
            c_val = str(attrs['cite'])
            all_citations.add((c_val, line))

        # Check row citations in tables
        if kind == 'table':
            for ridx, r_attrs in enumerate(block.get('row_attributes', [])):
                if 'cite' in r_attrs:
                    r_line = block.get('row_lines', [])[ridx] if ridx < len(block.get('row_lines', [])) else line
                    all_citations.add((str(r_attrs['cite']), r_line))

        # Rule W001: Heading hierarchy skip
        if kind == 'header':
            level = block.get('level', 1)
            if last_heading_level > 0 and level > last_heading_level + 1:
                issues.append(LintIssue(
                    'warning',
                    'W001',
                    f"Skipped heading level: jumped from H{last_heading_level} to H{level}",
                    line=line,
                    col=1
                ))
            last_heading_level = level

        # Rule W002: Empty table
        if kind == 'table':
            rows = content or []
            if len(rows) <= 1:
                issues.append(LintIssue('warning', 'W002', "Table has no data rows", line=line, col=1))

        # Rule W003: Missing image alt text
        if isinstance(content, list):
            for node in content:
                if isinstance(node, dict) and node.get('kind') == 'image':
                    if not node.get('text', '').strip():
                        issues.append(LintIssue('warning', 'W003', "Image is missing alt text", line=line, col=1))

        # Rule I001: Paragraph claim without citation
        if kind == 'paragraph':
            text_raw = "".join(node if isinstance(node, str) else node.get('text', '') for node in (content or []))
            claim_phrases = ["it was proven", "studies show", "research shows", "research demonstrates", "evidence suggests"]
            is_claim_phrase = any(phrase in text_raw.lower() for phrase in claim_phrases)
            if (is_claim_phrase or attrs.get('type') in ('claim', 'assertion')) and 'cite' not in attrs:
                issues.append(LintIssue('info', 'I001', "Factual or conclusive claim made without citation", line=line, col=1))

    # Check unreferenced / dangling citations
    for cite_id, cite_line in all_citations:
        if cite_id not in defined_refs:
            issues.append(LintIssue('warning', 'W004', f"Citation [{cite_id}] has no matching reference definition", line=cite_line, col=1))

    return issues
