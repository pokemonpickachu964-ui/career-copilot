"""Render the sample resumes to PDF with fpdf2 (no LaTeX, no headless browser)."""
from pathlib import Path

from seed.resumes import build_resume_texts

SEED_DIR = Path(__file__).resolve().parents[2] / "seed"
RESUME_DIR = SEED_DIR / "resume_files"


def _write_pdf(text: str, target: Path) -> None:
    from fpdf import FPDF

    pdf = FPDF(format="A4", unit="mm")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.set_margins(18, 18, 18)
    pdf.add_page()
    for index, raw in enumerate(text.split("\n")):
        line = raw.strip()
        if not line:
            pdf.ln(2)
            continue
        if index == 0:
            pdf.set_font("Helvetica", "B", 18)
        elif line.isupper() and len(line) < 30:
            pdf.ln(1.5)
            pdf.set_font("Helvetica", "B", 11)
        elif line.startswith("- "):
            pdf.set_font("Helvetica", "", 9.5)
            pdf.set_x(22)
        else:
            pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(0, 5, line.replace("\u2013", "-").replace("\u2019", "'"), new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(target))


def ensure_sample_resumes(force: bool = False) -> dict[str, Path]:
    RESUME_DIR.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}
    for name, text in build_resume_texts().items():
        target = RESUME_DIR / name
        if force or not target.exists() or target.stat().st_size < 500:
            _write_pdf(text, target)
        written[name] = target
    return written
