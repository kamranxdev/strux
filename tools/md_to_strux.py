
import re
import sys
import argparse

def convert_line(line):
    line = line.rstrip()
    if not line:
        return ""

    # Convert Headers
    # MD: # Title
    # Strux: # Title {type:header}
    if line.startswith("#"):
        return f"{line} {{type:header}}"

    # Convert Lists
    # MD: - Item
    # Strux: - Item {type:list_item}
    if line.strip().startswith("- "):
        return f"{line} {{type:list_item}}"

    # Convert Quotes
    # MD: > Quote
    # Strux: > Quote {type:quote}
    if line.strip().startswith("> "):
        return f"{line} {{type:quote}}"

    # Convert Tables (Basic heuristic)
    # MD: | A | B |
    # Strux: | A | B |
    if line.strip().startswith("|") and line.strip().endswith("|"):
        return line # Tables usually compatible, might add attrs later

    # Default to Paragraph
    # Check if it looks like a fact (contains numbers or specific keywords)
    # This is a naive heuristic for demonstration
    if any(char.isdigit() for char in line):
        return f"{line} {{type:fact}}"
    
    return line

def convert_markdown(text):
    lines = text.split('\n')
    strux_lines = []
    
    for line in lines:
        strux_lines.append(convert_line(line))
        
    return '\n'.join(strux_lines)

def main():
    parser = argparse.ArgumentParser(description="Convert Markdown to Strux")
    parser.add_argument("input", help="Input markdown file")
    args = parser.parse_args()
    
    try:
        with open(args.input, 'r') as f:
            content = f.read()
        
        strux_content = convert_markdown(content)
        print(strux_content)
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
