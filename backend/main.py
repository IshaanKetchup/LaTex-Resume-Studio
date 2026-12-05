"""Resume editor backend: JSON storage, Jinja2 -> LaTeX, PDF compile, exports."""
import io, json, re, shutil, subprocess, tempfile, zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader

from seed import make_seed

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA, BACKUPS = ROOT / "data", ROOT / "data" / "backups"
FILE = DATA / "resume.json"
MAX_BACKUPS = 30
DEFAULT_HEADING_COLOR = "#00FFFF"
HEX_COLOR = re.compile(r"#[0-9A-Fa-f]{6}\Z")


# ---------- storage ----------
def read_data():
    if not FILE.exists():
        write_data(make_seed())
    data = json.loads(FILE.read_text(encoding="utf-8"))
    settings = data.get("settings")
    if not isinstance(settings, dict):
        settings = {}
        data["settings"] = settings
    color = settings.get("section_heading_color", DEFAULT_HEADING_COLOR)
    settings["section_heading_color"] = color.upper() if isinstance(color, str) and HEX_COLOR.fullmatch(color) else DEFAULT_HEADING_COLOR
    return data


def validate_resume(data):
    if not isinstance(data, dict):
        raise HTTPException(400, "Invalid resume data")
    if not isinstance(data.get("profile"), dict) or not isinstance(data.get("sections"), list):
        raise HTTPException(400, "Invalid resume data")
    settings = data.setdefault("settings", {})
    if not isinstance(settings, dict):
        raise HTTPException(400, "Invalid resume settings")

    color = settings.get("section_heading_color", DEFAULT_HEADING_COLOR)

    if not isinstance(color, str) or not HEX_COLOR.fullmatch(color):
        color = DEFAULT_HEADING_COLOR

    settings["section_heading_color"] = color.upper()
    return data


def write_data(d):
    BACKUPS.mkdir(parents=True, exist_ok=True)
    text = json.dumps(d, indent=2, ensure_ascii=False)
    if FILE.exists():
        if FILE.read_text(encoding="utf-8") == text:
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        shutil.copy(FILE, BACKUPS / f"resume-{stamp}.json")
        for old in sorted(BACKUPS.glob("resume-*.json"))[:-MAX_BACKUPS]:
            old.unlink()
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(FILE)


# ---------- LaTeX ----------
TEX_MAP = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
           "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def tex(value):
    """Escape plain text for LaTeX. Light markup allowed: **bold** and [text](url)."""
    s = re.sub(r"\s*\n\s*", " ", str(value or "")).strip()
    s = re.sub(r"[\\&%$#_{}~^]", lambda m: TEX_MAP[m.group()], s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
               lambda m: r"\href{%s}{%s}" % (m.group(2).replace(r"\textasciitilde{}", "~"), m.group(1)), s)
    return re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", s)


def url(value):
    return re.sub(r"([%#])", r"\\\1", str(value or "").strip())


def fullurl(value):
    v = str(value or "").strip()
    return url(v if v.startswith(("http://", "https://", "mailto:")) else "https://" + v)


env = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=False,
                  block_start_string="<%", block_end_string="%>",
                  variable_start_string="<<", variable_end_string=">>",
                  comment_start_string="<#", comment_end_string="#>",
                  trim_blocks=True, lstrip_blocks=True)
env.filters["tex"] = tex


def render_tex(d):
    d = validate_resume(d)
    p = d["profile"]
    sep = "\\quad\\quad "
    c1 = [r"\href{mailto:%s}{%s}" % (url(p["email"]), tex(p["email"]))] if p.get("email") else []
    c1 += [tex(p["phone"])] if p.get("phone") else []
    c2 = [r"\href{%s}{%s}" % (fullurl(p[k]), tex(p[k])) for k in ("linkedin", "github") if p.get(k)]
    lines = [(tex(p["subtitle"]), r" \\")] if p.get("subtitle") else []
    lines += [(sep.join(c), r" \\[0.2em]") for c in (c1, c2) if c]
    header_lines = [t + (s if i < len(lines) - 1 else "") for i, (t, s) in enumerate(lines)]
    sections = []
    for s in d["sections"]:
        entries = [
            dict(e, bullets=[b for b in e.get("bullets", []) if str(b).strip()])
            for e in s["entries"]
            if e.get("visible", True)
        ]
        if s.get("visible", True) and entries:
            sections.append({**s, "entries": entries})

    return env.get_template("resume.tex.j2").render(
        p=p,
        sections=sections,
        br=r" \\",
        header_lines=header_lines,
        heading_color=d["settings"]["section_heading_color"][1:]
    )


def compile_pdf(source):
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "main.tex").write_text(source, encoding="utf-8")

        if shutil.which("pdflatex"):
            cmds = [["pdflatex", "-interaction=nonstopmode",
                    "-halt-on-error", "main.tex"]] * 2
        elif shutil.which("latexmk"):
            cmds = [["latexmk", "-pdf", "-interaction=nonstopmode",
                    "-halt-on-error", "main.tex"]]
        else:
            raise HTTPException(
                503,
                "No LaTeX engine found. Install TeX Live or MiKTeX."
            )

        output = []

        try:
            for cmd in cmds:
                result = subprocess.run(
                    cmd,
                    cwd=tmp,
                    capture_output=True,
                    text=True,
                    timeout=120
                )

                if result.stdout:
                    output.append(result.stdout)
                if result.stderr:
                    output.append(result.stderr)

                if result.returncode != 0:
                    break

        except subprocess.TimeoutExpired:
            raise HTTPException(500, "LaTeX compilation timed out.")

        pdf = t / "main.pdf"

        if not pdf.exists() or pdf.stat().st_size == 0:
            log_path = t / "main.log"
            if log_path.exists():
                output.append(log_path.read_text(errors="ignore"))

            details = "\n".join(output)[-6000:]
            raise HTTPException(
                500,
                "LaTeX compilation failed:\n" + details
            )

        return pdf.read_bytes()




README = """Resume - Overleaf project
=========================

1. In Overleaf: New Project -> Upload Project -> select this ZIP.
2. Main document: main.tex. Compiler: pdfLaTeX. Click Recompile.

Locally: `latexmk -pdf main.tex` (or `pdflatex main.tex` twice).
No other files are needed; only standard TeX Live packages are used
(geometry, helvet, xcolor, hyperref, titlesec, enumitem, hyphenat).
"""

# ---------- API ----------
app = FastAPI(title="LaTeX Resume Editor")


@app.get("/api/resume")
def get_resume():
    return read_data()


@app.put("/api/resume")
def put_resume(d: dict = Body(...)):
    d = validate_resume(d)
    write_data(d)
    return {"ok": True}


@app.post("/api/preview")
def preview(d: Any = Body(default=None)):
    if not isinstance(d, dict):
        raise HTTPException(400, "Preview body must be a JSON object")
    source = render_tex(validate_resume(d))
    return Response(
        compile_pdf(source),
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="resume-preview.pdf"', "Cache-Control": "no-store"}
    )


@app.get("/api/backups")
def list_backups():
    return [f.name for f in sorted(BACKUPS.glob("resume-*.json"), reverse=True)] if BACKUPS.exists() else []


@app.post("/api/restore/{name}")
def restore(name: str):
    if not re.fullmatch(r"resume-[\d-]+\.json", name) or not (BACKUPS / name).exists():
        raise HTTPException(404, "Backup not found")
    write_data(json.loads((BACKUPS / name).read_text(encoding="utf-8")))
    return read_data()


@app.get("/api/export/{kind}")
def export(kind: str, download: int = Query(0)):
    source = render_tex(read_data())
    if kind == "tex":
        body, mime, fname = source.encode("utf-8"), "application/x-tex", "main.tex"
    elif kind == "pdf":
        body, mime, fname = compile_pdf(source), "application/pdf", "resume.pdf"
    elif kind == "zip":
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("main.tex", source)
            z.writestr("README.md", README)
        body, mime, fname = buf.getvalue(), "application/zip", "resume-overleaf.zip"
    else:
        raise HTTPException(404)
    disp = "attachment" if download else "inline"
    return Response(body, media_type=mime, headers={"Content-Disposition": f'{disp}; filename="{fname}"'})


app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
