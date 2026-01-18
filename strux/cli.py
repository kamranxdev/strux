import argparse
import sys
import json
import os
from .parser import parse
from .validator import validate

def main():
    parser = argparse.ArgumentParser(description="Strux CLI Tool")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Parse Command
    parse_parser = subparsers.add_parser("parse", help="Parse a Strux file to AST JSON")
    parse_parser.add_argument("file", help="Path to the Strux file")
    parse_parser.add_argument("--pretty", action="store_true", help="Pretty print JSON output")

    # Validate Command
    validate_parser = subparsers.add_parser("validate", help="Validate a Strux file")
    validate_parser.add_argument("file", help="Path to the Strux file")

    args = parser.parse_args()

    if args.command == "parse":
        run_parse(args.file, args.pretty)
    elif args.command == "validate":
        run_validate(args.file)
    else:
        parser.print_help()
        sys.exit(1)

def run_parse(filepath, pretty):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        base_path = os.path.dirname(os.path.abspath(filepath))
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
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        base_path = os.path.dirname(os.path.abspath(filepath))
        ast = parse(content, base_path=base_path)
        
        validate(ast)
        print(f"Validation Successful: {filepath}")
        
    except ValueError as e:
        print(f"Validation Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error during validation: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
