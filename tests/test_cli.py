import pytest
import sys
import os
import json
from unittest.mock import patch, MagicMock
from strux.cli import main

@pytest.fixture
def mock_file(tmp_path):
    f = tmp_path / "valid.strux"
    f.write_text("# Hello {type:header}", encoding="utf-8")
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
        assert e.type == SystemExit
        assert e.value.code == 1
    
    captured = capsys.readouterr()
    assert "Validation Error" in captured.err
    assert "Duplicate meta key" in captured.err
