"""Word export that follows the on-screen design: layout, font and accent colour, on A4.

Everything is ordinary paragraphs (no tables, text boxes or images), so Word, Google Docs and ATS parsers read the
text in its natural order. Section headings keep their normal case in the file and are shown in capitals with a
font effect, so extracted text stays readable. Works with pydantic models or any object with the same attributes."""
import io
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

# XML 1.0 cannot contain control characters; ordinary unicode is preserved.
_CTRL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')
FONTS = {'sans': 'Arial', 'serif': 'Georgia'}
DARK, MID, SOFT, HAIR = '111111', '333333', '555555', 'D4D4D4'

# vm/hm = page margins in mm. head = how section headings look (rule, bar, plain, centre).
LAYOUTS = {
    'classic': dict(vm=15, hm=18, body=10, name=20, title=11, contact=9, head_pt=9.5, gap=8, item=4, align='left', head='rule', sep=' | ', name_c='accent'),
    'modern': dict(vm=14, hm=18, body=10, name=24, title=11, contact=9, head_pt=9.5, gap=9, item=4, align='left', head='bar', sep=' | ', name_c='dark'),
    'minimal': dict(vm=18, hm=22, body=10, name=21, title=8.5, contact=9, head_pt=8.5, gap=13, item=5, align='center', head='plain', sep='  \u00b7  ', name_c='dark'),
    'elegant': dict(vm=16, hm=20, body=10, name=22, title=10.5, contact=9, head_pt=9.5, gap=10, item=4, align='center', head='centre', sep='  |  ', name_c='accent'),
    'compact': dict(vm=12, hm=15, body=9, name=18, title=10, contact=8.5, head_pt=9, gap=6, item=2.5, align='left', head='rule', sep=' | ', name_c='accent'),
}


def _clean(s):
    return _CTRL.sub('', str(s or '')).strip()


def _hex(value, default='1F2937'):
    v = str(value or '').lstrip('#')
    return v.upper() if re.fullmatch(r'[0-9a-fA-F]{6}', v) else default


def _set_fonts(rpr, name):
    fonts = rpr.find(qn('w:rFonts'))
    if fonts is None:
        fonts = OxmlElement('w:rFonts')
        rpr.insert(0, fonts)
    for k in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        fonts.set(qn(k), name)


_RPR_AFTER_SPACING = ('w:w', 'w:kern', 'w:position', 'w:sz', 'w:szCs', 'w:highlight', 'w:u', 'w:effect', 'w:bdr', 'w:shd',
                      'w:fitText', 'w:vertAlign', 'w:rtl', 'w:cs', 'w:em', 'w:lang', 'w:eastAsianLayout', 'w:specVanish', 'w:oMath')
_PPR_AFTER_BDR = ('w:shd', 'w:tabs', 'w:suppressAutoHyphens', 'w:kinsoku', 'w:wordWrap', 'w:overflowPunct', 'w:topLinePunct',
                  'w:autoSpaceDE', 'w:autoSpaceDN', 'w:bidi', 'w:adjustRightInd', 'w:snapToGrid', 'w:spacing', 'w:ind',
                  'w:contextualSpacing', 'w:mirrorIndents', 'w:suppressOverlap', 'w:jc', 'w:textDirection', 'w:textAlignment',
                  'w:textboxTightWrap', 'w:outlineLvl', 'w:divId', 'w:cnfStyle', 'w:rPr', 'w:sectPr', 'w:pPrChange')


class Builder:
    def __init__(self, font, accent, spec):
        self.font, self.accent, self.s = font, accent, spec
        self.doc = Document()
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Mm(210), Mm(297)
        sec.top_margin = sec.bottom_margin = Mm(spec['vm'])
        sec.left_margin = sec.right_margin = Mm(spec['hm'])
        self.text_w = 210 - 2 * spec['hm']
        normal = self.doc.styles['Normal']
        normal.font.name = font
        normal.font.size = Pt(spec['body'])
        _set_fonts(normal.element.get_or_add_rPr(), font)
        normal.paragraph_format.space_after = Pt(0)
        normal.paragraph_format.line_spacing = 1.12

    # ---- low-level helpers
    def color(self, c):
        return self.accent if c == 'accent' else c

    def para(self, before=0, after=0, align=None, style=None, keep_next=False):
        p = self.doc.add_paragraph(style=style)
        pf = p.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        pf.keep_with_next = keep_next
        if align == 'center':
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return p

    def run(self, p, text, size=None, bold=False, italic=False, color=DARK, caps=False, track=0):
        r = p.add_run(text)
        r.font.name = self.font
        r.font.size = Pt(size or self.s['body'])
        r.font.bold, r.font.italic = bold, italic
        r.font.color.rgb = RGBColor.from_string(self.color(color))
        if caps:
            r.font.all_caps = True
        rpr = r._r.get_or_add_rPr()
        _set_fonts(rpr, self.font)
        if track:  # letter spacing in twentieths of a point
            sp = OxmlElement('w:spacing')
            sp.set(qn('w:val'), str(int(track * 20)))
            rpr.insert_element_before(sp, *_RPR_AFTER_SPACING)
        return r

    def border(self, p, side, color, sz=6, space=1, val='single'):
        ppr = p._p.get_or_add_pPr()
        bdr = ppr.find(qn('w:pBdr'))
        if bdr is None:
            bdr = OxmlElement('w:pBdr')
            ppr.insert_element_before(bdr, *_PPR_AFTER_BDR)
        el = OxmlElement(f'w:{side}')
        el.set(qn('w:val'), val)
        el.set(qn('w:sz'), str(sz))
        el.set(qn('w:space'), str(space))
        el.set(qn('w:color'), self.color(color))
        bdr.append(el)  # callers add sides in schema order: top, left, bottom, right

    def row(self, left, right='', *, lbold=True, litalic=False, rital=False, before=0, size=None, keep_next=True):
        """Left text with right-aligned text (dates, score, tech) on the same line."""
        p = self.para(before=before, keep_next=keep_next)
        p.paragraph_format.tab_stops.add_tab_stop(Mm(self.text_w), WD_TAB_ALIGNMENT.RIGHT)
        self.run(p, left, size=size, bold=lbold, italic=litalic, color=DARK if lbold else MID)
        if right:
            self.run(p, '\t' + right, size=(size or self.s['body']) - 0.5, italic=rital, color=SOFT)
        return p

    def bullet(self, text):
        p = self.para(after=1.2, style='List Bullet')
        self.run(p, text)
        return p

    # ---- pieces
    def header(self, r):
        s, c = self.s, self.s['align']
        name, title = _clean(r.name), _clean(r.title)
        parts = [_clean(r.email), _clean(r.phone), _clean(r.location)] + [_clean(x) for x in (r.links or '').split(',')]
        contact = s['sep'].join(x for x in parts if x)
        p = self.para(align=c, after=1)
        if self.s['head'] == 'bar':  # modern: a heavy accent bar above the name
            self.border(p, 'top', 'accent', sz=36, space=8)
            p.paragraph_format.space_before = Pt(2)
        self.run(p, name or 'Your Name', size=s['name'], bold=s['head'] != 'plain', color=s['name_c'] if s['name_c'] != 'dark' else DARK,
                 track=1.2 if s['head'] in ('plain', 'centre') else 0)
        if title:
            p = self.para(align=c, after=1.5)
            if s['head'] == 'plain':
                self.run(p, title, size=s['title'], color=SOFT, caps=True, track=2.2)
            elif s['head'] == 'bar':
                self.run(p, title, size=s['title'], bold=True, color='accent')
            else:
                self.run(p, title, size=s['title'], bold=s['head'] == 'rule', italic=s['head'] == 'centre', color=MID)
        if contact:
            p = self.para(align=c, after=1)
            self.run(p, contact, size=s['contact'], color=SOFT)
            if s['head'] == 'centre':  # elegant: a double rule under the header
                self.border(p, 'bottom', 'accent', sz=6, space=7, val='double')
                p.paragraph_format.space_after = Pt(2)

    def heading(self, text):
        s = self.s
        size, style = s['head_pt'], s['head']
        p = self.para(before=s['gap'], after=3, keep_next=True, align='center' if style == 'centre' else None)
        if style == 'rule':  # classic, compact: accent text with a rule underneath
            self.run(p, text, size=size, bold=True, color='accent', caps=True, track=1)
            self.border(p, 'bottom', 'accent', sz=8, space=1)
        elif style == 'bar':  # modern: dark text with an accent bar on the left and a hairline underneath
            p.paragraph_format.left_indent = Pt(9)
            self.run(p, text, size=size, bold=True, color=DARK, caps=True, track=1.2)
            self.border(p, 'left', 'accent', sz=24, space=6)
            self.border(p, 'bottom', HAIR, sz=4, space=3)
        elif style == 'plain':  # minimal: small grey spaced capitals, no rule
            p.paragraph_format.space_before = Pt(s['gap'] + 1)
            self.run(p, text, size=size, bold=True, color=SOFT, caps=True, track=2.4)
        else:  # centre (elegant): centred accent capitals with a thin rule
            self.run(p, text, size=size, bold=True, color='accent', caps=True, track=2)
            self.border(p, 'bottom', 'accent', sz=4, space=2)
        return p


def build(r, tpl=None):
    """Return the .docx bytes for resume `r` using the design in `tpl` (layout, font, accent)."""
    layout = getattr(tpl, 'layout', 'classic') or 'classic'
    spec = dict(LAYOUTS.get(layout, LAYOUTS['classic']))
    b = Builder(FONTS.get(getattr(tpl, 'font', 'sans'), 'Arial'), _hex(getattr(tpl, 'accent', None)), spec)
    b.header(r)

    edu = [e for e in r.edu if _clean(e.school) or _clean(e.degree)]
    skills = [x for x in r.skills if _clean(x.v)]
    exp = [x for x in r.exp if _clean(x.role) or _clean(x.org) or _clean(x.bullets)]
    pro = [x for x in r.projects if _clean(x.name) or _clean(x.bullets)]
    extras = [_clean(x) for x in (r.extras or '').splitlines() if _clean(x)]
    gap = b.s['item']

    if _clean(r.summary):
        b.heading('Summary')
        b.run(b.para(), _clean(r.summary))
    if edu:
        b.heading('Education')
        for i, e in enumerate(edu):
            b.row(_clean(e.school), _clean(e.dates), before=gap if i else 0)
            sub = _clean(e.degree)
            if sub or _clean(e.score):
                b.row(sub, _clean(e.score), lbold=False, litalic=True, rital=False, keep_next=False)
    if skills:
        b.heading('Skills')
        for x in skills:
            p = b.para(after=1.5)
            if _clean(x.l):
                b.run(p, _clean(x.l) + ': ', bold=True)
            b.run(p, _clean(x.v))
    if exp:
        b.heading('Experience')
        for i, x in enumerate(exp):
            b.row(_clean(x.role), _clean(x.dates), before=gap if i else 0)
            if _clean(x.org):
                b.row(_clean(x.org), '', lbold=False, litalic=True)
            for line in _clean(x.bullets).splitlines():
                if _clean(line):
                    b.bullet(_clean(line))
    if pro:
        b.heading('Projects')
        for i, x in enumerate(pro):
            b.row(_clean(x.name), _clean(x.tech), rital=True, before=gap if i else 0)
            for line in _clean(x.bullets).splitlines():
                if _clean(line):
                    b.bullet(_clean(line))
    if extras:
        b.heading('Achievements')
        for line in extras:
            b.bullet(line)

    props = b.doc.core_properties
    props.title = f'{_clean(r.name)} - Resume'.strip(' -')
    props.author = _clean(r.name)
    out = io.BytesIO()
    b.doc.save(out)
    return out.getvalue()
