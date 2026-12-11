"""Unit tests for the LaTeX CvCompiler module."""

import subprocess
from pathlib import Path

import pytest

from sitebuilder.config import CvConfig
from sitebuilder.cv import CvCompiler, LatexCompilerKind


class FakeRunner:
    """Fake CommandRunner for deterministic unit testing without TeX installed."""

    def __init__(self, available: set[str], *, fail: bool = False) -> None:
        self._available = available
        self._fail = fail
        self.commands: list[list[str]] = []

    def which(self, binary: str) -> str | None:
        return f"/usr/local/bin/{binary}" if binary in self._available else None

    def run(self, command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
        self.commands.append(command)
        if self._fail:
            return subprocess.CompletedProcess(command, returncode=1, stdout="", stderr="TeX error")
        (cwd / "resume.pdf").write_bytes(b"%PDF-1.5 fake pdf")
        (cwd / "resume.aux").write_text("aux", encoding="utf-8")
        return subprocess.CompletedProcess(command, returncode=0, stdout="ok", stderr="")


def test_cv_compiler_uses_xelatex_and_cleans_aux(tmp_path: Path) -> None:
    cv_dir = tmp_path / "cv"
    cv_dir.mkdir()
    (cv_dir / "resume.tex").write_text("\\documentclass{awesome-cv}", encoding="utf-8")
    out_pdf = tmp_path / "assets" / "custom" / "cv.pdf"

    runner = FakeRunner({"xelatex"})
    compiler = CvCompiler(CvConfig(cv_dir=cv_dir, output_pdf=out_pdf), runner=runner)
    result = compiler.compile()

    assert result.compiler == LatexCompilerKind.XELATEX
    assert out_pdf.exists()
    assert not (cv_dir / "resume.aux").exists()
    assert len(runner.commands) == 2


def test_cv_compiler_falls_back_to_tectonic(tmp_path: Path) -> None:
    cv_dir = tmp_path / "cv"
    cv_dir.mkdir()
    (cv_dir / "resume.tex").write_text("\\documentclass{awesome-cv}", encoding="utf-8")
    out_pdf = tmp_path / "assets" / "custom" / "cv.pdf"

    runner = FakeRunner({"tectonic"})
    compiler = CvCompiler(CvConfig(cv_dir=cv_dir, output_pdf=out_pdf), runner=runner)
    result = compiler.compile()

    assert result.compiler == LatexCompilerKind.TECTONIC
    assert len(runner.commands) == 1
    assert out_pdf.read_bytes().startswith(b"%PDF-")


def test_cv_compiler_raises_helpful_error_when_missing(tmp_path: Path) -> None:
    cv_dir = tmp_path / "cv"
    cv_dir.mkdir()
    (cv_dir / "resume.tex").write_text("\\documentclass{awesome-cv}", encoding="utf-8")

    compiler = CvCompiler(CvConfig(cv_dir=cv_dir), runner=FakeRunner(set()))
    with pytest.raises(RuntimeError, match="brew install tectonic"):
        compiler.compile()
