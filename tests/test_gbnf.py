import pytest
from strux.gbnf import get_strux_gbnf, pydantic_to_gbnf
from pydantic import BaseModel
from typing import List

class Vulnerability(BaseModel):
    cve: str
    severity: str
    component: str

class SecurityReport(BaseModel):
    title: str
    vulnerabilities: List[Vulnerability]
    recommendations: List[str]
    score: float

def test_get_strux_gbnf_structure():
    gbnf = get_strux_gbnf()
    assert "root ::=" in gbnf
    assert "meta-line" in gbnf
    assert "def-line" in gbnf
    assert "import-line" in gbnf
    assert "table-line" in gbnf
    assert "tool-block" in gbnf
    assert "plain-text" in gbnf
    # Attributes support arrays
    assert r"\[" in gbnf

def test_pydantic_to_gbnf_custom_schema():
    grammar = pydantic_to_gbnf(SecurityReport)
    assert "root ::=" in grammar
    # Title header
    assert '"# " [^\r\n]+' in grammar
    # Table rule
    assert "table-vulnerabilities ::=" in grammar
    assert "Cve | Severity | Component" in grammar
    # List rule
    assert "list-recommendations ::=" in grammar
    assert '"- " [^\r\n]+' in grammar
    # Meta score rule
    assert '"@meta score:"' in grammar

def test_pydantic_to_gbnf_fallback():
    assert pydantic_to_gbnf("not_a_model") == get_strux_gbnf()
    assert pydantic_to_gbnf(None) == get_strux_gbnf()
