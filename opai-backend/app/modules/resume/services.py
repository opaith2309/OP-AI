"""Local deterministic analysis, bounded document import, and ATS-friendly text/DOCX output."""
import base64
import binascii
import io
import re
import zipfile
from pathlib import PurePath

from docx import Document
from docx.shared import Inches, Pt
from pypdf import PdfReader
from fastapi import HTTPException

MAX_FILE = 2 * 1024 * 1024
MAX_TEXT = 40000


def blocks(r):
    def line(*s):
        return ' | '.join(x.strip() for x in s if x.strip())
    yield '', [(r.name, False), (r.title, False), (line(r.email, r.phone, r.location, r.links), False)]
    yield 'Summary', [(r.summary, False)]
    yield 'Education', [(line(x.school, x.degree, x.dates, x.score), False) for x in r.edu]
    yield 'Skills', [(f'{x.l}: {x.v}' if x.l else x.v, False) for x in r.skills if x.v.strip()]
    for title, rows in [('Experience', r.exp), ('Projects', r.projects)]:
        out = []
        for x in rows:
            head = line(x.role, x.org, x.dates) if title == 'Experience' else line(x.name, x.tech)
            out.append((head, False))
            out.extend((b.strip(), True) for b in x.bullets.splitlines() if b.strip())
        yield title, out
    yield 'Achievements', [(b.strip(), True) for b in r.extras.splitlines() if b.strip()]


def export_resume(r, fmt):
    groups = [(title, [(s, b) for s, b in rows if s.strip()]) for title, rows in blocks(r)]
    if fmt == 'txt':
        return '\n\n'.join('\n'.join(([title.upper()] if title else []) + [(' - ' if b else '') + s for s, b in rows]) for title, rows in groups if rows).encode('utf-8')
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = sec.bottom_margin = Inches(.65)
    sec.left_margin = sec.right_margin = Inches(.75)
    style = doc.styles['Normal']
    style.font.name = 'Arial'
    style.font.size = Pt(10)
    style.paragraph_format.space_after = Pt(3)
    for title, rows in groups:
        if not rows:
            continue
        if title:
            doc.add_heading(title, level=2)
        for i, (s, bullet) in enumerate(rows):
            # XML 1.0 cannot contain control characters; preserve ordinary unicode.
            s = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]', '', s)
            if not title and i == 0 and r.name.strip():
                doc.add_heading(s, 0)
            else:
                doc.add_paragraph(s, style='List Bullet' if bullet else 'Normal')
    f = io.BytesIO(); doc.save(f)
    return f.getvalue()


def extract_text(filename, encoded):
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        raise HTTPException(422, 'Invalid file encoding.') from None
    if not data or len(data) > MAX_FILE:
        raise HTTPException(413, 'Resume files must be between 1 byte and 2 MB.')
    ext = PurePath(filename).suffix.lower()
    try:
        if ext in ('.txt', '.md'):
            text = data.decode('utf-8-sig')
        elif ext == '.pdf':
            if not data.startswith(b'%PDF-'):
                raise ValueError('Invalid PDF')
            pdf = PdfReader(io.BytesIO(data), strict=False)
            if pdf.is_encrypted or len(pdf.pages) > 25:
                raise HTTPException(422, 'Use an unlocked PDF of at most 25 pages.')
            parts = []
            for page in pdf.pages:
                parts.append(page.extract_text() or '')
                if sum(map(len, parts)) >= MAX_TEXT:
                    break
            text = '\n'.join(parts)
        elif ext == '.docx':
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                entries = z.infolist()
                if len(entries) > 300 or sum(x.file_size for x in entries) > 12 * 1024 * 1024:
                    raise HTTPException(413, 'DOCX expands beyond the processing limit.')
                if 'word/document.xml' not in z.namelist():
                    raise ValueError('Not a Word document')
            doc = Document(io.BytesIO(data))
            text = '\n'.join([p.text for p in doc.paragraphs] + [' | '.join(cell.text for cell in row.cells) for table in doc.tables for row in table.rows])
        else:
            raise HTTPException(415, 'Use PDF, DOCX, TXT or Markdown.')
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, 'Could not extract readable text from this file.') from None
    text = text.replace('\x00', '').strip()
    if len(text) < 30:
        raise HTTPException(422, 'Not enough readable text. Scanned PDFs need OCR before upload.')
    return {'text': text[:MAX_TEXT], 'truncated': len(text) > MAX_TEXT}


def analyse(text, keywords):
    """A transparent checklist score, not a proprietary ATS score or hiring probability."""
    ls = [x.strip() for x in text.splitlines() if x.strip()]
    n = len(text.split())
    bullets = [re.sub(r'^[-•*·–▪●]\s*', '', x) for x in ls if re.match(r'^[-•*·–▪●]\s*', x)]
    if not bullets:
        bullets = [x for x in ls if len(x.split()) >= 7 and '@' not in x]
    verbs = set('built created implemented developed designed led improved reduced increased optimized automated delivered launched tested managed analyzed analysed deployed integrated wrote resolved collaborated trained evaluated contributed maintained researched'.split())
    heads = [x.lower().strip(': ') for x in ls if len(x) < 45]
    parts, tips = [], []
    def part(name, pts, max_pts, tip):
        parts.append({'label': name, 'pts': round(pts, 1), 'max': max_pts})
        if pts < max_pts: tips.append(tip)
    contact = bool(re.search(r'\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b', text))
    links = bool(re.search(r'github\.com|linkedin\.com|https?://', text, re.I))
    part('Contact', 10 * contact + 5 * links, 15, 'Include an email and relevant professional links.')
    groups = [r'education|academics?', r'(technical )?skills', r'(work |professional )?experience|internships?|(?:personal )?projects?']
    part('Core sections', 10 * sum(any(re.fullmatch(p, h) for h in heads) for p in groups), 30, 'Use clear Education, Skills, and Experience or Projects headings.')
    part('Length', 15 if 150 <= n <= 750 else 7 if 80 <= n <= 1000 else 2, 15, 'Check that the resume is concise and has sufficient evidence; page count depends on formatting.')
    strong = sum(bool(b.split()) and b.split()[0].lower().strip('.,:') in verbs for b in bullets)
    numbers = sum(bool(re.search(r'\d', b)) for b in bullets)
    part('Action verbs', 20 * strong / max(1, len(bullets)), 20, 'Start bullets with accurate action verbs.')
    part('Measurable evidence', 20 * min(1, numbers / max(1, len(bullets)) / .5), 20, 'Add verified outcomes or scope where meaningful; never invent numbers.')
    kws = list(dict.fromkeys(x.strip().lower() for x in keywords if x.strip()))
    matched = [x for x in kws if re.search(r'(?<![a-z0-9+#.])' + re.escape(x) + r'(?![a-z0-9+#])', text, re.I)]
    if kws:
        part('Target keyword match', 20 * len(matched) / len(kws), 20, 'Review missing keywords; add only skills you genuinely have.')
    return {'score': round(100 * sum(x['pts'] for x in parts) / sum(x['max'] for x in parts)), 'parts': parts, 'tips': tips, 'matched': matched, 'missing': [x for x in kws if x not in matched], 'words': n, 'bullets': len(bullets), 'method': 'OPAI server checklist v1; not an employer ATS score.'}
