"""Convert generated Markdown (cover letter, interview prep, interim resume) to .docx."""
import io
import re
from docx import Document
from docx.shared import Pt, RGBColor

ACCENT = RGBColor(0x2A, 0x6F, 0x5C)


def _add_runs_with_bold(paragraph, text):
    """Handle **bold** inline segments."""
    parts = re.split(r"(\*\*.*?\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        else:
            paragraph.add_run(part)


def markdown_to_docx(md_text, title=None):
    """Return docx bytes for the given markdown string."""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    if title:
        doc.add_heading(title, level=0)

    lines = md_text.replace("\r\n", "\n").split("\n")
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            continue

        if line.startswith("### "):
            h = doc.add_heading(line[4:].strip(), level=3)
            for r in h.runs:
                r.font.color.rgb = ACCENT
        elif line.startswith("## "):
            h = doc.add_heading(line[3:].strip(), level=2)
            for r in h.runs:
                r.font.color.rgb = ACCENT
        elif line.startswith("# "):
            h = doc.add_heading(line[2:].strip(), level=1)
            for r in h.runs:
                r.font.color.rgb = ACCENT
        elif re.match(r"^\s*[-*]\s+", line):
            text = re.sub(r"^\s*[-*]\s+", "", line)
            p = doc.add_paragraph(style="List Bullet")
            _add_runs_with_bold(p, text)
        elif re.match(r"^\s*\d+\.\s+", line):
            text = re.sub(r"^\s*\d+\.\s+", "", line)
            p = doc.add_paragraph(style="List Number")
            _add_runs_with_bold(p, text)
        else:
            p = doc.add_paragraph()
            _add_runs_with_bold(p, line)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


def resume_json_to_markdown(profile, resume):
    """Render the structured {summary, bullets:[{id,text}]} resume payload as markdown,
    reusing the candidate's contact info/education/skills from the profile as-is
    (only the summary and experience bullets are LLM-rewritten)."""
    bullet_text = {b["id"]: b["text"] for b in resume.get("bullets", [])}
    lines = [f"# {profile.get('name', '')}", ""]
    contact = " | ".join(
        x for x in [profile.get("email"), profile.get("phone"), profile.get("linkedin_url")] if x
    )
    if contact:
        lines.append(contact)
        lines.append("")

    lines.append("## Summary")
    lines.append(resume.get("summary", profile.get("professional_summary", "")))
    lines.append("")

    lines.append("## Experience")
    for exp in profile.get("work_experience", []):
        end = "Present" if exp.get("current") else (exp.get("end_date") or "")
        lines.append(f"### {exp.get('title')} - {exp.get('company')} ({exp.get('start_date')} - {end})")
        for b in exp.get("bullets", []):
            lines.append(f"- {bullet_text.get(b['id'], b.get('text', ''))}")
        lines.append("")

    if profile.get("education"):
        lines.append("## Education")
        for edu in profile["education"]:
            lines.append(f"### {edu.get('degree')}, {edu.get('field')} - {edu.get('school')}")
        lines.append("")

    if profile.get("skills"):
        lines.append("## Skills")
        for group in profile["skills"]:
            lines.append(f"**{group.get('category')}:** {', '.join(group.get('items', []))}")
        lines.append("")

    return "\n".join(lines)
