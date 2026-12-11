"""Typed LaTeX CV compiler bridging cv/resume.tex to assets/custom/cv.pdf."""

import shutil
import subprocess
from enum import StrEnum
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel

from sitebuilder.config import CvConfig

_AUX_SUFFIXES = (".aux", ".log", ".out", ".fls", ".fdb_latexmk", ".synctex.gz")


class LatexCompilerKind(StrEnum):
    """Supported LaTeX engines for Awesome-CV (Unicode + custom OTF/TTF fonts)."""

    XELATEX = "xelatex"
    TECTONIC = "tectonic"


class CvBuildResult(BaseModel):
    """Output metadata from a successful CV PDF compilation."""

    compiler: LatexCompilerKind
    source_tex: Path
    output_pdf: Path
    size_bytes: int


class CommandRunner(Protocol):
    """Protocol for subprocess execution to support clean dependency injection in tests."""

    def which(self, binary: str) -> str | None: ...

    def run(self, command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]: ...


class SubprocessRunner:
    """Default production CommandRunner backed by shutil.which and subprocess.run."""

    def which(self, binary: str) -> str | None:
        return shutil.which(binary)

    def run(self, command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            command,
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
        )


class CvCompiler:
    """Compiles the Awesome-CV LaTeX document to the site's downloadable PDF."""

    def __init__(
        self,
        config: CvConfig,
        runner: CommandRunner | None = None,
    ) -> None:
        self._config = config
        self._runner: CommandRunner = runner or SubprocessRunner()

    def detect_compiler(self) -> LatexCompilerKind | None:
        """Return the first available Unicode-capable LaTeX compiler on PATH."""
        for candidate in (LatexCompilerKind.XELATEX, LatexCompilerKind.TECTONIC):
            if self._runner.which(candidate.value) is not None:
                return candidate
        return None

    def compile(self) -> CvBuildResult:
        """Compile cv/resume.tex into config.output_pdf and clean LaTeX auxiliary files."""
        source_tex = self._config.cv_dir / self._config.root_tex
        if not source_tex.exists():
            raise FileNotFoundError(f"LaTeX CV source not found: {source_tex}")

        compiler = self.detect_compiler()
        if compiler is None:
            raise RuntimeError(
                "No LaTeX compiler (xelatex or tectonic) found on PATH. "
                "Install locally with `brew install tectonic` "
                "(or `brew install --cask mactex-no-gui`), "
                "or push to GitHub where Actions compiles cv/resume.tex automatically."
            )

        commands = self._commands_for(compiler)
        for cmd in commands:
            proc = self._runner.run(cmd, cwd=self._config.cv_dir)
            if proc.returncode != 0:
                tail = (proc.stderr or proc.stdout)[-800:]
                raise RuntimeError(f"{compiler.value} failed (exit {proc.returncode}):\n{tail}")

        compiled_pdf = source_tex.with_suffix(".pdf")
        if not compiled_pdf.exists():
            raise RuntimeError(f"Expected compiled PDF was not produced: {compiled_pdf}")

        self._config.output_pdf.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(compiled_pdf, self._config.output_pdf)
        self._cleanup_aux_files(source_tex)

        return CvBuildResult(
            compiler=compiler,
            source_tex=source_tex,
            output_pdf=self._config.output_pdf,
            size_bytes=self._config.output_pdf.stat().st_size,
        )

    def _commands_for(self, compiler: LatexCompilerKind) -> list[list[str]]:
        if compiler == LatexCompilerKind.XELATEX:
            cmd = [
                LatexCompilerKind.XELATEX.value,
                "-interaction=nonstopmode",
                "-halt-on-error",
                self._config.root_tex,
            ]
            # Run twice so page totals and cross-references settle.
            return [cmd, cmd]
        return [
            [
                LatexCompilerKind.TECTONIC.value,
                "-X",
                "compile",
                self._config.root_tex,
            ]
        ]

    def _cleanup_aux_files(self, source_tex: Path) -> None:
        for suffix in _AUX_SUFFIXES:
            aux = source_tex.with_suffix(suffix)
            aux.unlink(missing_ok=True)
