import argparse
import sys
import json
import os
from .parser import parse
from .validator import validate
from .serializers import ast_to_strux, ast_to_html, ast_to_markdown
from .gbnf import get_strux_gbnf
from .benchmark import benchmark_content, format_benchmark_table

def main():
    parser = argparse.ArgumentParser(description="Strux CLI Tool - Deterministic DSL for LLM I/O")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Parse Command
    parse_parser = subparsers.add_parser("parse", help="Parse a Strux file to AST JSON")
    parse_parser.add_argument("file", help="Path to the Strux file")
    parse_parser.add_argument("--pretty", action="store_true", help="Pretty print JSON output")

    # Validate Command
    validate_parser = subparsers.add_parser("validate", help="Validate a Strux file")
    validate_parser.add_argument("file", help="Path to the Strux file")

    # Format Command
    fmt_parser = subparsers.add_parser("fmt", help="Format and canonicalize a Strux file")
    fmt_parser.add_argument("file", help="Path to the Strux file")
    fmt_parser.add_argument("-w", "--write", action="store_true", help="Write formatted output in-place")

    # HTML Transpile Command
    html_parser = subparsers.add_parser("html", help="Transpile a Strux file to semantic HTML5")
    html_parser.add_argument("file", help="Path to the Strux file (or '-' for stdin)")
    html_parser.add_argument("-o", "--output", help="Optional output HTML file path")
    html_parser.add_argument("--standalone", action="store_true", help="Generate complete standalone HTML5 document")

    # Markdown Transpile Command
    md_parser = subparsers.add_parser("md", help="Transpile a Strux file to standard CommonMark")
    md_parser.add_argument("file", help="Path to the Strux file (or '-' for stdin)")
    md_parser.add_argument("-o", "--output", help="Optional output Markdown file path")

    # Benchmark Command
    bench_parser = subparsers.add_parser("benchmark", help="Measure token savings vs JSON")
    bench_parser.add_argument("file", help="Path to the Strux file (or '-' for stdin)")

    # GBNF Command
    gbnf_parser = subparsers.add_parser("gbnf", help="Export GBNF grammar for llama.cpp / vLLM / Outlines")
    gbnf_parser.add_argument("-o", "--output", help="Optional output file path")

    # Lint Command
    lint_parser = subparsers.add_parser("lint", help="Lint a Strux file against strict constraints")
    lint_parser.add_argument("file", help="Path to the Strux file (or '-' for stdin)")

    args = parser.parse_args()

    if args.command == "parse":
        run_parse(args.file, args.pretty)
    elif args.command == "validate":
        run_validate(args.file)
    elif args.command == "fmt":
        run_fmt(args.file, args.write)
    elif args.command == "html":
        run_html(args.file, args.output, getattr(args, 'standalone', False))
    elif args.command == "md":
        run_md(args.file, args.output)
    elif args.command == "benchmark":
        run_benchmark(args.file)
    elif args.command == "gbnf":
        run_gbnf(args.output)
    elif args.command == "lint":
        run_lint(args.file)
    else:
        parser.print_help()
        sys.exit(1)

def _read_input(filepath):
    if filepath == "-":
        return sys.stdin.read(), "."
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    base_path = os.path.dirname(os.path.abspath(filepath))
    return content, base_path

def run_parse(filepath, pretty):
    try:
        content, base_path = _read_input(filepath)
        ast = parse(content, base_path=base_path)
        
        if pretty:
            print(json.dumps(ast, indent=2))
        else:
            print(json.dumps(ast))
            
    except Exception as e:
        print(f"Error parsing file: {e}", file=sys.stderr)
        sys.exit(1)

def run_validate(filepath):
    try:
        content, base_path = _read_input(filepath)
        ast = parse(content, base_path=base_path)
        
        validate(ast)
        print(f"Validation Successful: {filepath}")
        
    except ValueError as e:
        print(f"Validation Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error during validation: {e}", file=sys.stderr)
        sys.exit(1)

def run_fmt(filepath, in_place):
    try:
        content, base_path = _read_input(filepath)
        ast = parse(content, base_path=base_path)
        formatted = ast_to_strux(ast)

        if in_place:
            if filepath == "-":
                print("Error: Cannot format stdin in-place", file=sys.stderr)
                sys.exit(1)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(formatted + "\n")
            print(f"Formatted: {filepath}")
        else:
            print(formatted)
    except Exception as e:
        print(f"Error formatting file: {e}", file=sys.stderr)
        sys.exit(1)

def run_html(filepath, output_path, standalone=False):
    try:
        content, base_path = _read_input(filepath)
        ast = parse(content, base_path=base_path)
        doc_title = os.path.basename(filepath) if filepath != "-" else "Strux Document"
        html_out = ast_to_html(ast, standalone=standalone, title=doc_title)
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_out + "\n")
            print(f"HTML written to: {output_path}")
        else:
            print(html_out)
    except Exception as e:
        print(f"Error generating HTML: {e}", file=sys.stderr)
        sys.exit(1)

def run_md(filepath, output_path):
    try:
        content, base_path = _read_input(filepath)
        ast = parse(content, base_path=base_path)
        md_out = ast_to_markdown(ast)
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(md_out + "\n")
            print(f"Markdown written to: {output_path}")
        else:
            print(md_out)
    except Exception as e:
        print(f"Error generating Markdown: {e}", file=sys.stderr)
        sys.exit(1)

def run_benchmark(filepath):
    try:
        content, _ = _read_input(filepath)
        bench = benchmark_content(content)
        print(format_benchmark_table(bench))
    except Exception as e:
        print(f"Error benchmarking file: {e}", file=sys.stderr)
        sys.exit(1)

def run_gbnf(output_path):
    gbnf = get_strux_gbnf()
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(gbnf)
        print(f"GBNF grammar written to: {output_path}")
    else:
        print(gbnf)

def run_lint(filepath):
    try:
        from .validator import lint_document
        content, base_path = _read_input(filepath)
        issues = lint_document(content, base_path=base_path)

        errors = [i for i in issues if i.severity == 'error']
        warnings = [i for i in issues if i.severity == 'warning']
        infos = [i for i in issues if i.severity == 'info']

        if not issues:
            print(f"Lint Clean: {filepath}")
            return

        print(f"Lint results for {filepath}: {len(errors)} error(s), {len(warnings)} warning(s), {len(infos)} info(s):", file=sys.stderr)
        for issue in issues:
            loc = f"{filepath}:{issue.line}:{issue.col}"
            print(f"  {loc}: [{issue.severity.upper()}] ({issue.rule}) {issue.message}", file=sys.stderr)

        if errors:
            sys.exit(1)
    except Exception as e:
        print(f"Error linting file: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
