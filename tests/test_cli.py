import json

from uria.cli import main


def test_cli_writes_json_report(sample_path, tmp_path):
    destination = tmp_path / "report.json"
    status = main(["analyze", "--input", str(sample_path), "--output", str(destination)])
    assert status == 0
    report = json.loads(destination.read_text(encoding="utf-8"))
    assert report["summary"]["asset_count"] == 4


def test_cli_writes_to_stdout(sample_path, capsys):
    assert main(["analyze", "--input", str(sample_path)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["schema_version"] == 1


def test_cli_returns_error_for_invalid_input(tmp_path, capsys):
    source = tmp_path / "bad.json"
    source.write_text("{}", encoding="utf-8")
    assert main(["analyze", "--input", str(source)]) == 2
    assert "schema_version must be 1" in capsys.readouterr().err


def test_cli_refuses_to_overwrite_input(sample_path, capsys):
    assert main(["analyze", "--input", str(sample_path), "--output", str(sample_path)]) == 2
    assert "must differ from the input" in capsys.readouterr().err
