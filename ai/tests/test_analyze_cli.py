"""Tests du temps d'analyse et de la commande d'analyse (ai/core/analyze.py, Sprint 3).

Squelette factice de M3.5 (AI_POSE=fake) sur une vidéo de 10 s : aucune vraie vidéo, aucun serveur.
"""

import json
import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest

from ai.core import analyze as analysis
from ai.core.analyze import POSE_ENV, StageTimer, VideoInfo, analyze, fake_repetitions, read_video_info
from ai.tests.test_analyze_video import write_video
from coach_contracts.conventions import Exercise, Status

REPO = Path(__file__).resolve().parents[2]
SECONDS, FPS = 10.0, 30.0


@pytest.fixture
def fake_video(monkeypatch):
    """Toute vidéo dure 10 s à 30 images/s, en 1280 × 720, et donne le squelette factice."""
    frames = round(SECONDS * FPS)
    info = VideoInfo(fps=FPS, frame_count=frames, duration_s=frames / FPS, width=1280, height=720)
    monkeypatch.setattr(analysis, "read_video_info", lambda path: info)
    monkeypatch.setenv(POSE_ENV, "fake")
    return "video.mp4"


def test_the_size_of_the_video_is_read_with_its_rate(tmp_path):
    info = read_video_info(write_video(tmp_path / "petite.mp4", seconds=2))
    assert (info.width, info.height) == (64, 48)


def test_each_stage_of_an_analysis_is_timed_in_the_logs(fake_video, caplog):
    with caplog.at_level(logging.INFO, logger="ai.core.analyze"):
        result = analyze(fake_video, Exercise.ARM_ABDUCTION)
    assert result.status == Status.DONE
    line = next(record.getMessage() for record in caplog.records if record.getMessage().startswith("Analyse de"))
    assert "video.mp4 (arm_abduction, 300 images de 1280x720, 10.0 s)" in line
    for stage in ("contrôle", "squelette", "vérifications", "modèle", "module", "total"):
        assert f"{stage} " in line, stage


def test_the_timer_adds_up_the_stages():
    timer = StageTimer()
    timer.durations = {"squelette": 12.34, "module": 0.21}
    assert str(timer) == "squelette 12.3 s, module 0.2 s ; total 12.6 s"
    timer.lap("suite")
    assert list(timer.durations) == ["squelette", "module", "suite"] and timer.durations["suite"] >= 0


def test_the_command_line_prints_the_result_and_the_total_time(fake_video, capsys):
    assert analysis.main([fake_video, "arm_abduction"]) == 0
    out = capsys.readouterr().out
    result = json.loads(out[: out.rindex("}") + 1])
    assert result["status"] == "done" and result["repetitions"] == fake_repetitions(SECONDS)
    assert "Durée totale :" in out and "pour 10.0 s de vidéo" in out


def test_the_command_line_fails_on_an_unreadable_video(tmp_path, capsys):
    assert analysis.main([str(tmp_path / "absente.mp4"), "squat"]) == 1
    assert json.loads(capsys.readouterr().out.split("\nDurée totale")[0])["status"] == "failed"


def test_python_m_uses_the_registered_exercise_modules(tmp_path):
    video = write_video(tmp_path / "bras.mp4", seconds=10, fps=10.0)
    env = {**os.environ, POSE_ENV: "fake", "PYTHONIOENCODING": "utf-8"}
    run = subprocess.run(
        [sys.executable, "-m", "ai.core.analyze", video, "arm_abduction"],
        cwd=REPO,
        env=env,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    assert run.returncode == 0, run.stderr[-2000:]
    assert '"status": "done"' in run.stdout and "Analyse de bras.mp4" in run.stderr
