# Best Practices

To get the most out of Strux, follow these guidelines for writing clean, parsable, and semantic documents.

## 1. Explicit Attributes vs. Text Formatting

Avoid trying to use "Markdown hacks" for semantic meaning. Use attributes.

**Bad:**
```strux
This is **Important**.
```
*Why? Strux treats `**` as literal text. It won't bold it automatically unless your renderer handles it, and machines won't know it's "important".*

**Good:**
```strux
This is important. {priority:high}
```
*Why? Clean, machine-readable, and renderers can style distinct priorities easily.*

## 2. Citations as First-Class Citizens

Strux was designed for RAG (Retrieval Augmented Generation). Use the `cite` attribute standardly.

```strux
The mitochondria is the powerhouse of the cell. {cite:1}
```

This allows UI frontends to easily render checking/reference popups without using complex regex to find `[1]` in the text.

## 3. Tool Calls for Actions

If you are generating data for an Agent, keep "Thought" (reasoning) separate from "Action" (tools).

```strux
# Reasoning
The user wants to check the weather. I should use the weather tool.

@tool get_weather {location:"San Francisco, CA"}
@endtool
```

## 4. Flatten Your Lists

Strux enforces a flat structure. If you feel the need to nest lists, consider if your content is too complex.

**Instead of Valid (but unsupported) Nesting:**
```markdown
- Section A
  - Detail 1
  - Detail 2
```

**Use Headers or Grouping:**
```strux
## Section A
- Detail 1
- Detail 2
```

## 5. Metadata for Context

Use `@meta` fields to provide context to the LLM or the system parsing the file.

```strux
@meta type: "response"
@meta model: "gpt-4"
@meta latency: "20ms"
```

## 6. Escaping

Always escape double quotes inside attribute values.

**Bad:** `{msg:"Hello "World""}` (Parser error)
**Good:** `{msg:"Hello \"World\""}`
