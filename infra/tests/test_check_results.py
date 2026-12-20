"""Tests de infra/loadtest/check_results.py (M1.34) sur de petits fichiers .jtl écrits à la main."""

import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "check_results", Path(__file__).parents[1] / "loadtest" / "check_results.py"
)
check_results = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_results)

HEADER = "timeStamp,elapsed,label,responseCode,responseMessage,threadName,dataType,success,failureMessage,bytes\n"


@pytest.fixture(autouse=True)
def work_in_tmp(tmp_path, monkeypatch):
    # Le script n'ouvre que des fichiers du dossier de travail (en CI : le dépôt)
    monkeypatch.chdir(tmp_path)


def write_jtl(tmp_path, rows):
    jtl = tmp_path / "results.jtl"
    lines = [f"0,{elapsed},{label},200,OK,t-1,text,{str(success).lower()},,10\n" for label, elapsed, success in rows]
    jtl.write_text(HEADER + "".join(lines), encoding="utf-8")
    return jtl


def test_p95_by_rank():
    assert check_results.p95(list(range(1, 101))) == 95
    assert check_results.p95([7]) == 7


def test_request_id():
    assert check_results.request_id("P2 GET /me/program") == "P2"


def test_fast_requests_without_errors_pass(tmp_path):
    jtl = write_jtl(tmp_path, [("P2 GET /me/program", 40, True)] * 20 + [("K4 GET /videos", 60, True)] * 20)
    assert check_results.main([str(jtl)]) == 0


def test_slow_short_request_fails(tmp_path):
    jtl = write_jtl(tmp_path, [("P3 GET /videos (mes vidéos)", 900, True)] * 20)
    assert check_results.main([str(jtl), "--max-p95-ms", "500"]) == 1


def test_error_rate_fails(tmp_path):
    rows = [("K2 GET /kine/patients", 30, True)] * 98 + [("K2 GET /kine/patients", 30, False)] * 2
    jtl = write_jtl(tmp_path, rows)
    assert check_results.main([str(jtl)]) == 1  # 2 % > 1 %


def test_login_upload_and_total_are_not_limited_by_default(tmp_path):
    rows = [("P1 POST /auth/login (patient)", 2000, True), ("P4 POST /videos (envoi)", 3000, True),
            ("T1 Vidéo envoyée puis analysée (temps total)", 9000, True)]
    jtl = write_jtl(tmp_path, rows)
    assert check_results.main([str(jtl)]) == 0
    assert check_results.main([str(jtl), "--max-p95-upload-ms", "1000"]) == 1
    assert check_results.main([str(jtl), "--max-p95-total-ms", "5000"]) == 1


def test_missing_or_empty_file_fails(tmp_path):
    assert check_results.main([str(tmp_path / "absent.jtl")]) == 1
    empty = tmp_path / "empty.jtl"
    empty.write_text(HEADER, encoding="utf-8")
    assert check_results.main([str(empty)]) == 1


@pytest.mark.parametrize("raw", ["../results.jtl", "/etc/passwd", "results.txt", "sous/../../results.csv"])
def test_paths_outside_the_working_directory_or_not_results_are_refused(tmp_path, raw, capsys):
    outside = tmp_path.parent / "results.jtl"
    outside.write_text(HEADER, encoding="utf-8")
    assert check_results.main([raw]) == 1
    assert "refusé" in capsys.readouterr().err


def test_results_path_resolves_inside_the_working_directory(tmp_path):
    (tmp_path / "sous").mkdir()
    assert check_results.results_path("sous/../results.jtl") == Path(tmp_path).resolve() / "results.jtl"
    assert check_results.results_path("results.csv") == Path(tmp_path).resolve() / "results.csv"
    sous = (tmp_path / "sous").resolve()
    assert check_results.results_path("results.jtl", root=str(sous)) == sous / "results.jtl"


def test_summary_written_for_github(tmp_path, monkeypatch):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    jtl = write_jtl(tmp_path, [("P2 GET /me/program", 40, True)])
    check_results.main([str(jtl)])
    assert "| P2 GET /me/program | 1 | 0.0% | 40 | 500 | ok |" in summary.read_text(encoding="utf-8")
