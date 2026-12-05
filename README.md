# LaTeX Resume Editor

Edit your resume through forms; the app renders it to LaTeX (your original formatting) and PDF.

## Requirements
- Python 3.9+
- A LaTeX install with `latexmk` or `pdflatex` (TeX Live / MiKTeX / MacTeX). Needed only for PDF generation;
  `.tex` and ZIP export work without it. Required packages: geometry, helvet (psnfss), xcolor, hyperref, titlesec, enumitem, hyphenat.
- Internet access when loading the page (React, Tailwind and htm load from CDNs; there is no Node build step).

## Run
```bash
pip install -r requirements.txt
cd backend
uvicorn main:app --port 8000
```
Open http://localhost:8000. Your data lives in `data/resume.json`; every save keeps a timestamped backup in `data/backups/` (last 30).

## Layout
- `backend/main.py` – API, storage, LaTeX escaping, PDF compile, ZIP export
- `backend/templates/resume.tex.j2` – your original preamble and layout as a Jinja2 template
- `backend/seed.py` – initial content imported from your LaTeX (commented-out projects/certs are imported as hidden)
- `frontend/index.html` – React UI (no build step)

## Notes
- Plain text is escaped automatically (`& % $ # _ { } ~ ^ \`). In bullets, `**bold**` and `[text](url)` are supported.
- Hidden entries/sections stay in `data/resume.json` but are skipped in `.tex`/PDF; project numbers follow the visible projects.
