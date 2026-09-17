import pytest
from typing import List
from pydantic import BaseModel
from strux import to_pydantic, from_pydantic

class ResearchReport(BaseModel):
    title: str
    summary: str
    items: List[str]
    citations: List[int]

def test_to_pydantic_mapping():
    doc = """# AI Research 2026
Transformer scaling remains the dominant paradigm. {cite:1}
- Model parameters grew 4x {cite:2}
- Inference latency dropped 50% {cite:3}"""

    report = to_pydantic(doc, ResearchReport)
    assert report.title == "AI Research 2026"
    assert "Transformer scaling" in report.summary
    assert len(report.items) == 2
    assert report.citations == [1, 2, 3]

def test_from_pydantic_serialization():
    report = ResearchReport(
        title="Quarterly Review",
        summary="Execution remained strong across all business units.",
        items=["Revenue up 20%", "Margin at 40%"],
        citations=[10, 20]
    )
    serialized = from_pydantic(report)
    assert "# Quarterly Review" in serialized
    assert "Execution remained strong" in serialized
    assert "- Revenue up 20%" in serialized
    assert "- Margin at 40%" in serialized
