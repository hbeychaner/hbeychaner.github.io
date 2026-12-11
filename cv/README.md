# LaTeX CV Module (Awesome-CV)

This directory contains the LaTeX source for Brandon Eychaner's CV using the [Awesome-CV](https://github.com/posquit0/Awesome-CV) template (CC BY-SA 4.0).

## File Layout

- `resume.tex` — Root LaTeX document (name, tagline, links, section imports).
- `resume/expertise.tex` — Summary, skills, certifications, tools, and languages.
- `resume/skillsandexperience.tex` — Professional experience entries.
- `resume/academicwork.tex` — University teaching and research projects.
- `resume/education.tex` — Degrees and certifications.
- `awesome-cv.cls`, `fontawesome.sty`, `fonts/` — Template class and bundled fonts.

## Working with the CV in Your IDE

1. **Edit content**: Open any file under `cv/resume/*.tex` (e.g., `skillsandexperience.tex`) in VS Code / Antigravity IDE.
2. **Optional local PDF preview**:
   - Install a lightweight LaTeX engine via Homebrew:
     ```bash
     brew install tectonic
     ```
     *(or full TeX Live via `brew install --cask mactex-no-gui` for `xelatex`).*
   - Optionally install the **LaTeX Workshop** IDE extension for syntax highlighting and side-by-side PDF preview.
   - Run `make cv` from the repository root to compile `cv/resume.tex` directly into `assets/custom/cv.pdf`, then `make build` to refresh `dist/assets/cv.pdf`.
3. **Private contact info (email / phone) without exposing it to scrapers**:
   - `cv/resume.tex` intentionally omits your email address from the public repository.
   - For private job-application PDFs built locally, create a gitignored `cv/contact.tex` file containing:
     ```latex
     \email{your@email.com}
     \mobile{+420 ...}
     ```
   - `resume.tex` automatically includes `cv/contact.tex` when present locally, while public GitHub builds keep your email private.
4. **Automatic Web Publishing**:
   - On every push to `main`, `.github/workflows/deploy.yml` compiles `cv/resume.tex` with `xelatex` and publishes the fresh PDF to `/assets/cv.pdf` on `https://hbeychaner.github.io`.
