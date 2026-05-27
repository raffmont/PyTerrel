from __future__ import annotations

from pathlib import Path

from pyterrel.cli import main


def test_cli_validate_json_success() -> None:
    assert main(["examples/minimal.json", "--validate"]) == 0


def test_cli_validate_bad_config_fails(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text('{"grid": {"nx": 0, "ny": 1, "dgridkm": 1.0}}', encoding="utf-8")
    assert main([str(bad), "--validate"]) == 1


def test_cli_run_reports_error_for_bad_config(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text('{"grid": {"nx": 0, "ny": 1, "dgridkm": 1.0}}', encoding="utf-8")
    assert main([str(bad)]) == 2
