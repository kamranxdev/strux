import pytest
import sys
import os
import json
from unittest.mock import patch
from strux.cli import main

@pytest.fixture
def mock_file(tmp_path):
    f = tmp_path / "valid.strux"
    f.write_text("# Hello {type:header}\nParagraph text {cite:1}", encoding="utf-8")
    return str(f)

@pytest.fixture
def mock_invalid_file(tmp_path):
    f = tmp_path / "invalid.strux"
    f.write_text("@meta a:1\n@meta a:2", encoding="utf-8")
    return str(f)

def test_cli_parse(mock_file, capsys):
    with patch.object(sys, 'argv', ['strux', 'parse', mock_file]):
        main()
    captured = capsys.readouterr()
    assert '"Hello"' in captured.out
    assert '"kind": "header"' in captured.out

def test_cli_validate_success(mock_file, capsys):
    with patch.object(sys, 'argv', ['strux', 'validate', mock_file]):
        main()
    captured = capsys.readouterr()
    assert "Validation Successful" in captured.out

def test_cli_validate_fail(mock_invalid_file, capsys):
    with patch.object(sys, 'argv', ['strux', 'validate', mock_invalid_file]):
        with pytest.raises(SystemExit) as e:
            main()
        assert e.value.code == 1
    captured = capsys.readouterr()
    assert "Validation Error" in captured.err

def test_cli_fmt(mock_file, capsys):
    with patch.object(sys, 'argv', ['strux', 'fmt', mock_file]):
        main()
    captured = capsys.readouterr()
    assert "# Hello {type:header}" in captured.out

def test_cli_html(mock_file, capsys):
    with patch.object(sys, 'argv', ['strux', 'html', mock_file]):
        main()
    captured = capsys.readouterr()
    assert "<h1>Hello</h1>" in captured.out

def test_cli_md(mock_file, capsys):
    with patch.object(sys, 'argv', ['strux', 'md', mock_file]):
        main()
    captured = capsys.readouterr()
    assert "# Hello" in captured.out

def test_cli_benchmark(mock_file, capsys):
    with patch.object(sys, 'argv', ['strux', 'benchmark', mock_file]):
        main()
    captured = capsys.readouterr()
    assert "JSON (Pretty)" in captured.out
    assert "Strux" in captured.out

def test_cli_gbnf(capsys):
    with patch.object(sys, 'argv', ['strux', 'gbnf']):
        main()
    captured = capsys.readouterr()
    assert "root ::=" in captured.out

def test_cli_lint(mock_file, capsys):
    with patch.object(sys, 'argv', ['strux', 'lint', mock_file]):
        main()
    captured = capsys.readouterr()
    assert "Lint Clean" in captured.out
