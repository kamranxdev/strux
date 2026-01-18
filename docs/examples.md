# detailed_examples.md

This document provides a deep dive into the detailed examples found in the `examples` directory. These examples demonstrate the versatility of Strux across different domains and use cases.

## 1. Comprehensive Report ([Source](../examples/comprehensive_report.strux))

**Use Case**: professional reporting, market analysis, business intelligence.

**Key Features**:
- **Metadata**: `@meta` tags for author, date, and classification.
- **Headers**: Hierarchical headers (`#`, `##`) with IDs and types.
- **Tables**: Structured attributes per row (e.g., `{cite:4}`).
- **Quotes**: Blockquotes (`>`) with speaker attribution.
- **Tools**: Integration of a data visualization tool.

**Example Snippet**:
```strux
# Global Energy Transition Report {type:header id:main_title}
The transition to renewable energy is accelerating globally. {type:fact cite:1}
```

## 2. Scientific Paper ([Source](../examples/scientific_paper.strux))

**Use Case**: Academic research, technical notes, physics/math documentation.

**Key Features**:
- **LaTeX Math**: Extensive use of inline (`$`) and block (`$$`) math.
- **Domain Specifics**: `@meta domain: "Physics"`.
- **Complex Citations**: Linking facts to specific references/equations.
- **Tools**: Using a computational tool for verifying diagrams.

**Example Snippet**:
```strux
$$ \mathcal{L} = \frac{1}{2} (\partial_\mu \phi)(\partial^\mu \phi) - \frac{1}{2} m^2 \phi^2 $$
```

## 3. Developer Log ([Source](../examples/developer_log.strux))

**Use Case**: Incident response, debugging logs, technical post-mortems.

**Key Features**:
- **Code Blocks**: Syntax highlighting for Rust code.
- **Status Tracking**: Attributes like `{status:done}` or `{status:pending}` in lists.
- **Ticket Linking**: Headers linked to ticket IDs (`{ticket:8821}`).
- **Terminal Tools**: Simulating CLI commands for remediation.

**Example Snippet**:
```strux
@meta system: "linux"
## Incident Summary
The authentication service crashed at 03:00 UTC. {type:fact cite:log_22}
```

## Usage

To parse these examples using the Strux CLI:

```bash
python3 -m strux.cli parse examples/comprehensive_report.strux
```

These examples serve as the gold standard for generating valid Strux specifically tailored for complex, real-world outputs.
