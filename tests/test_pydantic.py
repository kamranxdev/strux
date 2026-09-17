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

def test_pydantic_roundtrip_fidelity():
    report = ResearchReport(
        title="Autonomous Systems 2026",
        summary="Decentralized multi-agent swarms achieved state of the art.",
        items=["Agent swarm coordination", "Latency reduced by 60%"],
        citations=[101, 102]
    )
    serialized = from_pydantic(report)
    deserialized = to_pydantic(serialized, ResearchReport)
    assert deserialized.title == report.title
    assert deserialized.summary == report.summary
    assert deserialized.items == report.items
    assert deserialized.citations == report.citations

class RegionMetric(BaseModel):
    region: str
    growth: str
    primary_source: str

class MarketAnalysis(BaseModel):
    title: str
    regions: List[RegionMetric]

def test_pydantic_table_mapping():
    doc = """# Global Renewable Energy
| Region | Growth | Primary Source |
| Europe | 15% | Wind |
| Asia | 25% | Solar |"""

    analysis = to_pydantic(doc, MarketAnalysis)
    assert analysis.title == "Global Renewable Energy"
    assert len(analysis.regions) == 2
    assert analysis.regions[0].region == "Europe"
    assert analysis.regions[0].growth == "15%"
    assert analysis.regions[1].primary_source == "Solar"

    # Serialize back
    serialized = from_pydantic(analysis)
    assert "| Europe | 15% | Wind |" in serialized
    assert "| Asia | 25% | Solar |" in serialized

    # Roundtrip
    roundtrip = to_pydantic(serialized, MarketAnalysis)
    assert len(roundtrip.regions) == 2
    assert roundtrip.regions[1].region == "Asia"

class ExecutiveSummary(BaseModel):
    summary: str

class StrategicPlan(BaseModel):
    title: str
    executive_summary: ExecutiveSummary

def test_pydantic_nested_model():
    doc = """# 2026 Master Plan
## Executive Summary
Strategic investments have reached critical mass."""

    plan = to_pydantic(doc, StrategicPlan)
    assert plan.title == "2026 Master Plan"
    assert "Strategic investments" in plan.executive_summary.summary
