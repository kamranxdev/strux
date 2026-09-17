"""
Rich diagnostic error classes for Strux compiler and validator.
Provides Rust/Python 3.12-style visual caret error reporting.
"""

def format_error_context(source_line: str, line_no: int, col: int = 1, length: int = 1, message: str = "") -> str:
    """Format a source code snippet with line numbers and a visual pointer."""
    gutter = f"{line_no:4d} | "
    margin = " " * len(gutter)
    pointer = (" " * (col - 1)) + ("^" * max(1, length))
    lines = [
        f"{gutter}{source_line}",
        f"{margin}{pointer}",
    ]
    if message:
        lines.append(f"{margin}{message}")
    return "\n".join(lines)

class StruxError(ValueError):
    """Base exception for all Strux compiler errors."""
    pass

class StruxSyntaxError(StruxError):
    """Raised when a syntax error is encountered during parsing."""
    def __init__(self, message: str, line: int = None, col: int = None, source_line: str = None):
        self.message = message
        self.line = line
        self.col = col
        self.source_line = source_line
        
        detail = message
        if source_line is not None and line is not None:
            context = format_error_context(source_line, line, col=col or 1, message=message)
            detail = f"Strux Syntax Error on line {line}:\n{context}"
        super().__init__(detail)

class StruxValidationError(StruxError):
    """Raised when an AST fails semantic validation constraints."""
    def __init__(self, message: str, line: int = None, source_line: str = None):
        self.message = message
        self.line = line
        self.source_line = source_line
        
        detail = message
        if line is not None:
            if source_line is not None:
                context = format_error_context(source_line, line, col=1, message=message)
                detail = f"Strux Validation Error on line {line}:\n{context}"
            else:
                detail = f"Strux Validation Error on line {line}: {message}"
        super().__init__(detail)
