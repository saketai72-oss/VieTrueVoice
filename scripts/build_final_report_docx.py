# -*- coding: utf-8 -*-
"""Build the official HUTECH Đồ án Chuyên ngành report (BM3 + BM4 compliant).

Generates both DOCX and PDF (via Word COM for automatic TOC/TOF/page-number update)
and saves to:
  1. C:\\Users\\saket\\Documents\\Đồ án chuyên ngành\\DACN_2380601959_NguyenThanhTai_BaoCaoChinhThuc.docx (.pdf)
  2. out/bao_cao_tong_hop/DACN_2380601959_NguyenThanhTai_BaoCaoChinhThuc.docx (.pdf)
"""

from __future__ import annotations

import pathlib
import re
import shutil
from xml.sax.saxutils import escape as xml_escape
import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "out" / "bao_cao_tong_hop" / "final_assets"
PLOTS = ROOT / "out" / "bao_cao_tong_hop" / "results" / "plots"
FULL_PLOTS = ROOT / "out" / "bao_cao_tong_hop" / "results" / "retraining_full" / "plots"
CERT_DIR = pathlib.Path(r"C:\Users\saket\Documents\Đồ án chuyên ngành\Certificate")

OUT_REPO = ROOT / "out" / "bao_cao_tong_hop" / "DACN_2380601959_NguyenThanhTai_BaoCaoChinhThuc.docx"
OUT_DOCS = pathlib.Path(
    r"C:\Users\saket\Documents\Đồ án chuyên ngành\DACN_2380601959_NguyenThanhTai_BaoCaoChinhThuc.docx"
)

FONT_NAME = "Times New Roman"
BLACK = RGBColor(0x00, 0x00, 0x00)
DARK_NAVY = RGBColor(0x16, 0x2B, 0x4C)


# ---------------------------------------------------------------------------
# XML & Formatting Helpers (BM3 & BM4 compliant)
# ---------------------------------------------------------------------------
def set_run_font(run, size: float = 13, bold: bool = False, italic: bool = False,
                 underline: bool = False, color: RGBColor = BLACK) -> None:
    run.font.name = FONT_NAME
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.underline = underline
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), FONT_NAME)


def configure_section_a4(section, top: float = 2.0, bottom: float = 2.5,
                         left: float = 3.0, right: float = 2.0) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(top)
    section.bottom_margin = Cm(bottom)
    section.left_margin = Cm(left)
    section.right_margin = Cm(right)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)


def add_bm3_page_border(section) -> None:
    sectPr = section._sectPr
    existing = sectPr.find(qn("w:pgBorders"))
    if existing is not None:
        sectPr.remove(existing)
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        '  <w:top w:val="thinThickSmallGap" w:sz="24" w:space="24" w:color="162B4C"/>'
        '  <w:left w:val="thinThickSmallGap" w:sz="24" w:space="24" w:color="162B4C"/>'
        '  <w:bottom w:val="thickThinSmallGap" w:sz="24" w:space="24" w:color="162B4C"/>'
        '  <w:right w:val="thickThinSmallGap" w:sz="24" w:space="24" w:color="162B4C"/>'
        "</w:pgBorders>"
    )
    sectPr.append(pgBorders)


def remove_page_border(section) -> None:
    sectPr = section._sectPr
    existing = sectPr.find(qn("w:pgBorders"))
    if existing is not None:
        sectPr.remove(existing)


def set_section_page_number(section, start: int | None = None, show: bool = True) -> None:
    section.footer.is_linked_to_previous = False
    section.header.is_linked_to_previous = False
    footer = section.footer
    for p in list(footer.paragraphs):
        p.text = ""
    if show:
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run()
        set_run_font(run, size=12)
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = " PAGE "
        fld_sep = OxmlElement("w:fldChar")
        fld_sep.set(qn("w:fldCharType"), "separate")
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        run._r.append(fld_begin)
        run._r.append(instr)
        run._r.append(fld_sep)
        run._r.append(fld_end)
    if start is not None:
        sectPr = section._sectPr
        pgNumType = sectPr.find(qn("w:pgNumType"))
        if pgNumType is None:
            pgNumType = OxmlElement("w:pgNumType")
            sectPr.append(pgNumType)
        pgNumType.set(qn("w:start"), str(start))


def add_field_paragraph(doc: docx.Document, instruction: str, placeholder: str = "") -> None:
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run()
    set_run_font(run, size=13)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    if placeholder:
        r_ph = p.add_run(placeholder)
        set_run_font(r_ph, size=12, italic=True)
    r_end = p.add_run()
    r_end._r.append(fld_end)


def setup_styles(doc: docx.Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = Pt(13)
    normal.font.color.rgb = BLACK
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), FONT_NAME)

    # BM4 Heading rules:
    # H1 (Chương): 16pt Bold | H2 (Mục): 14pt Bold | H3 (Tiểu mục): 14pt Italic | H4 (Tiểu mục con): 13pt Underline
    heading_specs = [
        ("Heading 1", 16, True, False, False, 0, 10, True, WD_ALIGN_PARAGRAPH.CENTER),
        ("Heading 2", 14, True, False, False, 10, 4, False, WD_ALIGN_PARAGRAPH.LEFT),
        ("Heading 3", 14, False, True, False, 8, 3, False, WD_ALIGN_PARAGRAPH.LEFT),
        ("Heading 4", 13, False, False, True, 6, 2, False, WD_ALIGN_PARAGRAPH.LEFT),
    ]
    for name, sz, b, it, ul, sb, sa, pbb, align in heading_specs:
        st = doc.styles[name]
        st.font.name = FONT_NAME
        st.font.size = Pt(sz)
        st.font.bold = b
        st.font.italic = it
        st.font.underline = ul
        st.font.color.rgb = BLACK
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.space_before = Pt(sb)
        st.paragraph_format.space_after = Pt(sa)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.page_break_before = pbb
        st.paragraph_format.alignment = align
        rPr = st.element.get_or_add_rPr()
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.insert(0, rFonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rFonts.set(qn(attr), FONT_NAME)

    # Dedicated caption styles so Word COM builds accurate List of Tables & List of Figures
    for cname, align, kwn in [
        ("TableCaption", WD_ALIGN_PARAGRAPH.CENTER, True),
        ("FigureCaption", WD_ALIGN_PARAGRAPH.CENTER, False),
    ]:
        st = doc.styles.add_style(cname, docx.enum.style.WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles["Normal"]
        st.font.name = FONT_NAME
        st.font.size = Pt(12)
        st.font.italic = True
        st.font.bold = False
        st.font.color.rgb = BLACK
        st.paragraph_format.alignment = align
        st.paragraph_format.line_spacing = 1.25
        st.paragraph_format.space_before = Pt(6 if cname == "TableCaption" else 2)
        st.paragraph_format.space_after = Pt(3 if cname == "TableCaption" else 8)
        st.paragraph_format.keep_with_next = kwn

    # TOC styles (compact & crisp per BM4)
    for toc_name in ("TOC 1", "TOC 2", "TOC 3"):
        try:
            st = doc.styles[toc_name]
        except KeyError:
            st = doc.styles.add_style(toc_name, docx.enum.style.WD_STYLE_TYPE.PARAGRAPH)
        st.font.name = FONT_NAME
        st.font.size = Pt(12)
        st.font.bold = toc_name == "TOC 1"
        st.font.color.rgb = BLACK
        st.paragraph_format.line_spacing = 1.15
        st.paragraph_format.space_before = Pt(2 if toc_name == "TOC 1" else 0.5)
        st.paragraph_format.space_after = Pt(1)


_INLINE_TAG_RE = re.compile(r"(<sub>.*?</sub>|<sup>.*?</sup>)")


def add_formatted_runs(p, text: str, size: float = 13, bold: bool = False,
                       italic: bool = False, color: RGBColor = BLACK) -> None:
    """Add text runs supporting explicit <sub>...</sub> and <sup>...</sup> tags."""
    for part in _INLINE_TAG_RE.split(text):
        if not part:
            continue
        if part.startswith("<sub>") and part.endswith("</sub>"):
            r = p.add_run(part[5:-6])
            set_run_font(r, size=size, bold=bold, italic=italic, color=color)
            r.font.subscript = True
        elif part.startswith("<sup>") and part.endswith("</sup>"):
            r = p.add_run(part[5:-6])
            set_run_font(r, size=size, bold=bold, italic=italic, color=color)
            r.font.superscript = True
        else:
            r = p.add_run(part)
            set_run_font(r, size=size, bold=bold, italic=italic, color=color)


def add_body(doc: docx.Document, text: str, bold_prefix: str = "", indent: bool = True) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.75)
    if bold_prefix:
        add_formatted_runs(p, bold_prefix, size=13, bold=True)
    add_formatted_runs(p, text, size=13)


def add_bullet(doc: docx.Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.left_indent = Cm(0.85)
    p.paragraph_format.first_line_indent = Cm(-0.35)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    rb = p.add_run("–  ")
    set_run_font(rb, size=13)
    if bold_prefix:
        add_formatted_runs(p, bold_prefix, size=13, bold=True)
    add_formatted_runs(p, text, size=13)


def add_heading(doc: docx.Document, level: int, text: str, page_break: bool | None = None) -> None:
    p = doc.add_paragraph(style=f"Heading {level}")
    if page_break is not None:
        p.paragraph_format.page_break_before = page_break
    r = p.add_run(text)
    if level == 1:
        set_run_font(r, size=16, bold=True)
    elif level == 2:
        set_run_font(r, size=14, bold=True)
    elif level == 3:
        set_run_font(r, size=14, italic=True)
    else:
        set_run_font(r, size=13, underline=True)


def add_front_title(doc: docx.Document, text: str, page_break: bool = True) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.page_break_before = page_break
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size=16, bold=True)


# ---------------------------------------------------------------------------
# Native Microsoft Word Office Math (OMML) Builders
# ---------------------------------------------------------------------------
MATH_NS = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def omml_r(text: str, normal: bool = False, bold: bool = False) -> str:
    esc = xml_escape(text)
    m_rpr = "<m:rPr><m:nor/></m:rPr>" if normal else ""
    w_bold = "<w:b/>" if bold else ""
    return (
        f"<m:r>{m_rpr}"
        f'<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math" w:cs="Cambria Math"/>{w_bold}<w:sz w:val="26"/></w:rPr>'
        f'<m:t xml:space="preserve">{esc}</m:t></m:r>'
    )


def omml_frac(num_xml: str, den_xml: str) -> str:
    return f"<m:f><m:num>{num_xml}</m:num><m:den>{den_xml}</m:den></m:f>"


def omml_sub(base_xml: str, sub_xml: str) -> str:
    return f"<m:sSub><m:e>{base_xml}</m:e><m:sub>{sub_xml}</m:sub></m:sSub>"


def omml_sup(base_xml: str, sup_xml: str) -> str:
    return f"<m:sSup><m:e>{base_xml}</m:e><m:sup>{sup_xml}</m:sup></m:sSup>"


def omml_subsup(base_xml: str, sub_xml: str, sup_xml: str) -> str:
    return f"<m:sSubSup><m:e>{base_xml}</m:e><m:sub>{sub_xml}</m:sub><m:sup>{sup_xml}</m:sup></m:sSubSup>"


def omml_sqrt(body_xml: str) -> str:
    return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{body_xml}</m:e></m:rad>'


def omml_delim(body_xml: str, beg: str = "(", end: str = ")") -> str:
    b_esc = xml_escape(beg)
    e_esc = xml_escape(end)
    return (
        f'<m:d><m:dPr><m:begChr m:val="{b_esc}"/><m:endChr m:val="{e_esc}"/></m:dPr>'
        f"<m:e>{body_xml}</m:e></m:d>"
    )


def omml_nary(sub_xml: str, sup_xml: str, body_xml: str, sym: str = "∑") -> str:
    s_esc = xml_escape(sym)
    return (
        f'<m:nary><m:naryPr><m:chr m:val="{s_esc}"/><m:limLoc m:val="undOvr"/></m:naryPr>'
        f"<m:sub>{sub_xml}</m:sub><m:sup>{sup_xml}</m:sup><m:e>{body_xml}</m:e></m:nary>"
    )


def omml_acc(base_xml: str, sym: str = "\u0303") -> str:
    return f'<m:acc><m:accPr><m:chr m:val="{xml_escape(sym)}"/></m:accPr><m:e>{base_xml}</m:e></m:acc>'


def omml_lim_low(base_xml: str, lim_xml: str) -> str:
    return f"<m:limLow><m:e>{base_xml}</m:e><m:lim>{lim_xml}</m:lim></m:limLow>"


def add_equation(doc: docx.Document, omml_body_xml: str, eq_num: str, note: str = "") -> None:
    """Insert a genuine Microsoft Word OMML equation with right-aligned numbering per BM4."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    widths = [Cm(14.0), Cm(2.0)]
    for i, w in enumerate(widths):
        tbl.rows[0].cells[i].width = w
    tbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )
    c0, c1 = tbl.rows[0].cells
    c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(4)
    p0.paragraph_format.space_after = Pt(4)
    p0.paragraph_format.line_spacing = 1.15
    omml_el = parse_xml(f"<m:oMathPara {MATH_NS}><m:oMath>{omml_body_xml}</m:oMath></m:oMathPara>")
    p0._p.append(omml_el)

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(4)
    p1.paragraph_format.space_after = Pt(4)
    r1 = p1.add_run(f"({eq_num})")
    set_run_font(r1, size=13)
    if note:
        add_body(doc, note, indent=False)


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=60, bottom=60, left=90, right=90) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        "</w:tcMar>"
    )
    tcPr.append(tcMar)


def add_tc_field(paragraph, text: str, flag: str) -> None:
    """Insert a locale-independent Word TC field so List of Tables/Figures works in all Word locales."""
    safe_text = text.replace('"', "'")
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f' TC "{safe_text}" \\f {flag} \\l "1" '
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def add_table(doc: docx.Document, caption: str, headers: list[str], rows: list[list[str]],
              col_widths_cm: list[float] | None = None, font_size: float = 10.5,
              right_cols: set[int] | None = None, center_cols: set[int] | None = None,
              source_note: str = "") -> None:
    # BM4: Table title ABOVE table
    if caption:
        p_cap = doc.add_paragraph(style="TableCaption")
        r_cap = p_cap.add_run(caption)
        set_run_font(r_cap, size=12, bold=True)
        add_tc_field(p_cap, caption, "t")

    n_cols = len(headers)
    tbl = doc.add_table(rows=1 + len(rows), cols=n_cols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    # Clean academic borders
    tbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="8" w:space="0" w:color="162B4C"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="162B4C"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="999999"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="999999"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
            "</w:tblBorders>"
        )
    )

    if col_widths_cm is None:
        w_each = 16.0 / n_cols
        col_widths_cm = [w_each] * n_cols

    # Header row
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    trPr.append(OxmlElement("w:cantSplit"))
    for j, h in enumerate(headers):
        c = hdr_row.cells[j]
        c.width = Cm(col_widths_cm[j])
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(c, "E8EEF5")
        set_cell_margins(c, top=48, bottom=48, left=70, right=70)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.1
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_formatted_runs(p, h, size=font_size, bold=True)

    # Body rows
    right_cols = right_cols or set()
    center_cols = center_cols or set()
    for i, row_data in enumerate(rows):
        row = tbl.rows[i + 1]
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row_data):
            c = row.cells[j]
            c.width = Cm(col_widths_cm[j])
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if bg != "FFFFFF":
                set_cell_shading(c, bg)
            set_cell_margins(c, top=38, bottom=38, left=70, right=70)
            p = c.paragraphs[0]
            if j in right_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            elif j in center_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.1
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_formatted_runs(p, val, size=font_size)

    if source_note:
        p_n = doc.add_paragraph()
        p_n.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_n.paragraph_format.space_before = Pt(2)
        p_n.paragraph_format.space_after = Pt(6)
        p_n.paragraph_format.line_spacing = 1.15
        r_n = p_n.add_run(source_note)
        set_run_font(r_n, size=11, italic=True)
    else:
        p_sp = doc.add_paragraph()
        p_sp.paragraph_format.space_before = Pt(0)
        p_sp.paragraph_format.space_after = Pt(4)
        p_sp.paragraph_format.line_spacing = 1.0


def add_figure(doc: docx.Document, img_path: pathlib.Path, caption: str,
               max_width_cm: float = 14.6, max_height_cm: float = 6.2) -> None:
    if not img_path.exists():
        raise FileNotFoundError(f"Missing figure asset: {img_path}")
    # Cap figure height conservatively so main report stays strictly inside 40-50 pages
    max_height_cm = min(max_height_cm, 6.4)
    with Image.open(img_path) as im:
        w_px, h_px = im.size
    aspect = h_px / max(w_px, 1)
    width_cm = max_width_cm
    height_cm = width_cm * aspect
    if height_cm > max_height_cm:
        height_cm = max_height_cm
        width_cm = height_cm / aspect

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.paragraph_format.line_spacing = 1.0
    run = p_img.add_run()
    run.add_picture(str(img_path), width=Cm(width_cm))

    # BM4: Figure title BELOW figure + locale-independent TC field
    p_cap = doc.add_paragraph(style="FigureCaption")
    r_cap = p_cap.add_run(caption)
    set_run_font(r_cap, size=11.5, italic=True)
    add_tc_field(p_cap, caption, "f")


# ---------------------------------------------------------------------------
# Cover Pages (Exact BM3_TrangBia_DACN.doc layout)
# ---------------------------------------------------------------------------
def build_cover_page(doc: docx.Document, section, with_border: bool = True) -> None:
    configure_section_a4(section, top=2.0, bottom=2.0, left=3.0, right=2.0)
    set_section_page_number(section, show=False)
    if with_border:
        add_bm3_page_border(section)
    else:
        remove_page_border(section)

    # HUTECH logo extracted from BM3
    p_logo = doc.add_paragraph()
    p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_logo.paragraph_format.space_before = Pt(6)
    p_logo.paragraph_format.space_after = Pt(6)
    p_logo.paragraph_format.line_spacing = 1.0
    r_logo = p_logo.add_run()
    r_logo.add_picture(str(ASSETS / "hutech_logo.png"), width=Cm(5.2))

    for txt, sz, b, sb, sa in [
        ("BỘ GIÁO DỤC VÀ ĐÀO TẠO", 13, False, 4, 2),
        ("TRƯỜNG ĐẠI HỌC CÔNG NGHỆ TP. HCM", 13, True, 0, 2),
        ("KHOA CÔNG NGHỆ THÔNG TIN", 13, True, 0, 36),
        ("ĐỒ ÁN CHUYÊN NGÀNH", 16, True, 16, 26),
        ("PHÁT TRIỂN VIETRUEVOICE:", 18, True, 6, 4),
        ("HỆ THỐNG PHÁT HIỆN GIỌNG NÓI GIẢ TIẾNG VIỆT QUA KÊNH THOẠI NÉN DỰA TRÊN HỌC BIỂU DIỄN TỰ GIÁM SÁT", 17, True, 0, 36),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(sb)
        p.paragraph_format.space_after = Pt(sa)
        p.paragraph_format.line_spacing = 1.3
        r = p.add_run(txt)
        set_run_font(r, size=sz, bold=b, color=DARK_NAVY if sz >= 16 else BLACK)

    # Metadata block matching BM3 (TNR 14pt)
    tbl = doc.add_table(rows=5, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )
    meta_rows = [
        ("Ngành:", "CÔNG NGHỆ THÔNG TIN", True),
        ("Chuyên ngành:", "TRÍ TUỆ NHÂN TẠO", True),
        ("Giảng viên hướng dẫn:", "TS. Nguyễn Quang Trung", False),
        ("Sinh viên thực hiện:", "Nguyễn Thành Tài", False),
        ("MSSV:", "2380601959          Lớp: 23DTHD5", False),
    ]
    for idx, (lbl, val, is_bold_val) in enumerate(meta_rows):
        r0, r1 = tbl.rows[idx].cells
        r0.width = Cm(6.0)
        r1.width = Cm(9.2)
        for c in (r0, r1):
            set_cell_margins(c, top=70, bottom=70, left=60, right=60)
        p0 = r0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p0.paragraph_format.line_spacing = 1.3
        p0.paragraph_format.space_after = Pt(2)
        run0 = p0.add_run(lbl)
        set_run_font(run0, size=14, bold=idx < 2)

        p1 = r1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p1.paragraph_format.line_spacing = 1.3
        p1.paragraph_format.space_after = Pt(2)
        run1 = p1.add_run(val)
        set_run_font(run1, size=14, bold=is_bold_val)

    p_loc = doc.add_paragraph()
    p_loc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_loc.paragraph_format.space_before = Pt(72)
    p_loc.paragraph_format.space_after = Pt(0)
    p_loc.paragraph_format.line_spacing = 1.3
    r_loc = p_loc.add_run("TP. Hồ Chí Minh, 2026")
    set_run_font(r_loc, size=15)


# ---------------------------------------------------------------------------
# Front Matter (Lời cam đoan, Mục lục, Danh mục viết tắt, Bảng, Hình)
# ---------------------------------------------------------------------------
def build_front_matter(doc: docx.Document) -> None:
    # Section 3: Lời cam đoan (no page number yet or start at 1 on Mục lục per BM4)
    sec_pledge = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section_a4(sec_pledge, top=2.0, bottom=2.5, left=3.0, right=2.0)
    remove_page_border(sec_pledge)
    set_section_page_number(sec_pledge, show=False)

    add_front_title(doc, "LỜI CAM ĐOAN", page_break=False)
    add_body(
        doc,
        "Tôi tên là Nguyễn Thành Tài (MSSV: 2380601959, lớp 23DTHD5, Khoa Công nghệ Thông tin, Trường Đại học Công nghệ TP. Hồ Chí Minh), xin cam đoan đồ án chuyên ngành với đề tài “Phát triển VieTrueVoice: Hệ thống phát hiện giọng nói giả tiếng Việt qua kênh thoại nén dựa trên học biểu diễn tự giám sát” là công trình nghiên cứu, thiết kế và cài đặt do tôi trực tiếp thực hiện dưới sự hướng dẫn của TS. Nguyễn Quang Trung.",
    )
    add_body(
        doc,
        "Toàn bộ số liệu khảo sát người dùng, phép đo nghe mù ban đầu, bộ dữ liệu đối xứng, kết quả huấn luyện đối chứng, kết quả kiểm chứng toàn tập qua ba seed và mã nguồn kiểm thử tự động trình bày trong báo cáo đều trung thực, có nguồn gốc tái lập rõ ràng và không sao chép trái phép từ công trình khác. Mọi công trình, bài báo khoa học, bộ dữ liệu mở và mã nguồn nền tảng được tham khảo đều đã được trích dẫn đầy đủ trong mục Tài liệu tham khảo.",
    )
    add_body(
        doc,
        "Trong quá trình thực hiện đồ án, tôi có sử dụng các công cụ hỗ trợ Trí tuệ Nhân tạo (Antigravity Agent, Claude, Gemini) để hỗ trợ tra cứu cú pháp, sinh khung kiểm thử đơn vị, tối ưu cấu hình triển khai và biên tập định dạng tài liệu. Toàn bộ thiết kế thí nghiệm, quy tắc chống rò rỉ dữ liệu, kịch bản huấn luyện, đối chiếu số liệu thực nghiệm và lập luận khoa học đều do tôi trực tiếp chạy thực tế, kiểm chứng độc lập và chịu hoàn toàn trách nhiệm về tính chính xác.",
        bold_prefix="Khai báo minh bạch về sử dụng công cụ Trí tuệ Nhân tạo (AI): ",
    )

    p_sig = doc.add_paragraph()
    p_sig.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_sig.paragraph_format.space_before = Pt(24)
    p_sig.paragraph_format.space_after = Pt(4)
    p_sig.paragraph_format.line_spacing = 1.4
    for line, b, it in [
        ("TP. Hồ Chí Minh, ngày 24 tháng 12 năm 2026\n", False, True),
        ("Sinh viên thực hiện\n", True, False),
        ("(Ký và ghi rõ họ tên)\n\n\n\n", False, True),
        ("Nguyễn Thành Tài", True, False),
    ]:
        r = p_sig.add_run(line)
        set_run_font(r, size=13, bold=b, italic=it)

    # Section 4: Main numbered body starting at page 1 (Mục lục -> Tài liệu tham khảo -> Phụ lục)
    sec_main = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section_a4(sec_main, top=2.0, bottom=2.5, left=3.0, right=2.0)
    remove_page_border(sec_main)
    set_section_page_number(sec_main, start=1, show=True)

    add_front_title(doc, "MỤC LỤC", page_break=False)
    add_field_paragraph(doc, 'TOC \\o "1-3" \\h \\z \\u', "[Mục lục sẽ được Word tự động cập nhật]")

    # Danh mục chữ viết tắt (xếp theo thứ tự A, B, C theo chuẩn BM4)
    add_front_title(doc, "DANH MỤC CÁC KÝ HIỆU, CÁC CHỮ VIẾT TẮT", page_break=True)
    abbr_rows = [
        ["AAC-LC", "Advanced Audio Coding – Low Complexity (chuẩn nén tin nhắn thoại Zalo 76 kbps)"],
        ["AASIST", "Audio Anti-Spoofing using Integrated Spectro-Temporal Graph Attention"],
        ["ADR", "Architecture Decision Record (Hồ sơ quyết định kiến trúc)"],
        ["AM-Softmax", "Additive Margin Softmax (Hàm mất mát biên góc cộng tính)"],
        ["AMP", "Automatic Mixed Precision (Huấn luyện độ chính xác hỗn hợp FP16/FP32)"],
        ["AMR-NB", "Adaptive Multi-Rate Narrowband (chuẩn nén thoại di động băng hẹp 8 kHz, 12,2 kbps)"],
        ["AP", "Average Precision (Độ chính xác trung bình trên đường cong Precision–Recall)"],
        ["APCER", "Attack Presentation Classification Error Rate (Tỷ lệ bỏ sót giọng giả / FNR)"],
        ["API", "Application Programming Interface (Giao diện lập trình ứng dụng)"],
        ["ASR", "Automatic Speech Recognition (Nhận dạng tiếng nói tự động)"],
        ["ASV", "Automatic Speaker Verification (Xác minh danh tính người nói tự động)"],
        ["BPCER", "Bona Fide Presentation Classification Error Rate (Tỷ lệ báo nhầm giọng thật / FPR)"],
        ["CER", "Character Error Rate (Tỷ lệ lỗi ký tự)"],
        ["CFM", "Conditional Flow Matching (Khớp dòng có điều kiện)"],
        ["CI", "Confidence Interval / Continuous Integration (Khoảng tin cậy / Tích hợp liên tục)"],
        ["CM", "Countermeasure (Biện pháp / mô hình chống giả mạo giọng nói)"],
        ["DET", "Detection Error Tradeoff (Đường cong đánh đổi sai số phát hiện)"],
        ["ECE", "Expected Calibration Error (Sai số hiệu chuẩn xác suất kỳ vọng)"],
        ["EER", "Equal Error Rate (Tỷ lệ lỗi cân bằng tại điểm FAR = FRR)"],
        ["F0", "Fundamental Frequency (Tần số cơ bản của thanh quản, đơn vị Hz)"],
        ["FNR / FPR", "False Negative Rate / False Positive Rate (Tỷ lệ âm tính giả / dương tính giả)"],
        ["G.711 A-law", "Chuẩn nén PCM logarit thoại cố định PSTN băng hẹp 8 kHz, 64 kbps"],
        ["GAT / HS-GAL", "Graph Attention Network / Heterogeneous Stacking Graph Attention Layer"],
        ["GMM", "Gaussian Mixture Model (Mô hình hỗn hợp Gauss)"],
        ["Grad-CAM", "Gradient-weighted Class Activation Mapping (Bản đồ kích hoạt theo gradient)"],
        ["HMAC-SHA256", "Hash-based Message Authentication Code sử dụng hàm băm SHA-256"],
        ["LFCC / MFCC", "Linear / Mel-Frequency Cepstral Coefficients (Hệ số phổ tần tuyến tính / Mel)"],
        ["LUFS", "Loudness Units relative to Full Scale (Đơn vị đo độ to âm thanh theo chuẩn EBU R128)"],
        ["minDCF", "Minimum Detection Cost Function (Hàm chi phí phát hiện cực tiểu chuẩn NIST)"],
        ["NFR", "Non-Functional Requirement (Yêu cầu phi chức năng)"],
        ["OOD", "Out-of-Distribution (Dữ liệu ngoài phân phối huấn luyện)"],
        ["Opus", "Chuẩn nén âm thanh mã nguồn mở IETF RFC 6716 (Zalo Voice Note 24 kbps)"],
        ["PII", "Personally Identifiable Information (Dữ liệu cá nhân định danh)"],
        ["RawBoost", "Kỹ thuật tăng cường nhiễu và méo phi tuyến trực tiếp trên sóng âm miền thời gian"],
        ["ROC-AUC", "Receiver Operating Characteristic – Area Under Curve (Diện tích dưới đường cong ROC)"],
        ["RTF", "Real-Time Factor (Hệ số thời gian thực = thời gian xử lý / thời lượng âm thanh)"],
        ["RVQ", "Residual Vector Quantization (Lượng tử hóa vector phần dư)"],
        ["SHA-256", "Secure Hash Algorithm 256-bit (Thuật toán băm mật mã ẩn danh)"],
        ["SNR", "Signal-to-Noise Ratio (Tỷ số tín hiệu trên nhiễu, đơn vị dB)"],
        ["SSL", "Self-Supervised Learning (Học biểu diễn tự giám sát)"],
        ["STFT", "Short-Time Fourier Transform (Biến đổi Fourier ngắn hạn)"],
        ["TDD", "Test-Driven Development (Phát triển phần mềm hướng kiểm thử)"],
        ["t-SNE", "t-Distributed Stochastic Neighbor Embedding (Chiếu giảm chiều trực quan hóa)"],
        ["TTS", "Text-to-Speech (Tổng hợp tiếng nói từ văn bản)"],
        ["WER", "Word Error Rate (Tỷ lệ lỗi từ)"],
    ]
    # Pack abbreviations into 4 compact columns (fits cleanly on 1 single page, excluded from List of Tables)
    half = (len(abbr_rows) + 1) // 2
    abbr_4col = []
    for i in range(half):
        l_k, l_v = abbr_rows[i]
        r_k, r_v = abbr_rows[i + half] if (i + half) < len(abbr_rows) else ("", "")
        abbr_4col.append([l_k, l_v, r_k, r_v])
    add_table(
        doc,
        "",
        ["Viết tắt", "Nghĩa đầy đủ", "Viết tắt", "Nghĩa đầy đủ"],
        abbr_4col,
        col_widths_cm=[2.2, 5.8, 2.2, 5.8],
        font_size=9.5,
    )

    add_front_title(doc, "DANH MỤC CÁC BẢNG", page_break=True)
    add_field_paragraph(doc, 'TOC \\f t \\h \\z', "[Danh mục bảng sẽ được Word tự động cập nhật]")

    add_front_title(doc, "DANH MỤC CÁC HÌNH VẼ, ĐỒ THỊ", page_break=True)
    add_field_paragraph(doc, 'TOC \\f f \\h \\z', "[Danh mục hình vẽ sẽ được Word tự động cập nhật]")


# ---------------------------------------------------------------------------
# CHƯƠNG 1. TỔNG QUAN
# ---------------------------------------------------------------------------
def build_chapter_1(doc: docx.Document) -> None:
    add_heading(doc, 1, "CHƯƠNG 1. TỔNG QUAN")

    add_heading(doc, 2, "1.1 Giới thiệu đề tài và tổng quan nghiên cứu liên quan")

    add_heading(doc, 3, "1.1.1 Bối cảnh và vấn đề nghiên cứu")
    add_body(
        doc,
        "Sự bùng nổ của các mô hình tổng hợp tiếng nói (TTS) thế hệ mới và kỹ thuật nhân bản giọng nói ít mẫu (Zero-Shot Voice Cloning) như F5-TTS, VieNeu-TTS v3 Turbo hay OmniVoice CFM cho phép tổng hợp đoạn thoại giống giọng một cá nhân cụ thể chỉ từ 3 đến 5 giây âm thanh tham chiếu thu thập từ mạng xã hội. Tại Việt Nam và trên thế giới, tội phạm công nghệ cao đã lợi dụng khả năng này để thực hiện các cuộc gọi hoặc gửi tin nhắn thoại mạo danh người thân, cấp trên nhằm giục nạn nhân chuyển tiền khẩn cấp. Các cảnh báo chính thức từ Cục An toàn thông tin (Bộ Khoa học và Công nghệ) [3] và Ủy ban Thương mại Liên bang Hoa Kỳ (FTC) [6] cho thấy thủ đoạn giả mạo giọng nói ngày càng tinh vi, đánh trực tiếp vào trạng thái hoảng loạn và khoảng thời gian ra quyết định rất ngắn của nạn nhân.",
    )
    add_body(
        doc,
        "Vấn đề nghiên cứu cốt lõi của đồ án được tóm lược trong một phát biểu: người nhận được tin nhắn thoại hoặc cuộc gọi mang âm sắc giống người thân yêu cầu chuyển tiền gấp hiện thiếu một công cụ thẩm định nhanh giọng nói thật/giả qua kênh thoại bị nén, nên buộc phải dựa vào cảm nhận tai người trong tình huống chịu áp lực tâm lý. Trên thực tế sử dụng tại Việt Nam, đoạn thoại gần như không bao giờ ở dạng phòng thu không nén mà phải đi qua các chuẩn nén mất mát mạnh như Opus (24 kbps), AAC-LC (76 kbps) trên Zalo, Messenger, Telegram hoặc các chuẩn băng hẹp 8 kHz như AMR-NB (12,2 kbps) và G.711 A-law (64 kbps) trên mạng di động và điện thoại cố định [18]. Quá trình mã hóa nén này cắt bỏ dải tần số cao trên 3,4 kHz, làm biến dạng pha cục bộ qua biến đổi MDCT và đưa thêm nhiễu lượng tử hóa, khiến các bộ phát hiện được huấn luyện trên dữ liệu sạch suy giảm mạnh hiệu năng do hiện tượng lệch miền nén kênh (Codec Domain Shift) [11], [17].",
    )
    add_body(
        doc,
        "Bên cạnh thách thức về kênh truyền, bài toán chống giả mạo tiếng Việt còn gặp hai khoảng trống lớn. Thứ nhất, các bộ chuẩn đánh giá kinh điển như ASVspoof 2021 [11] tập trung chủ yếu vào tiếng Anh, thiếu đặc thù sáu thanh điệu biến thiên tần số cơ bản (F0) của tiếng Việt. Thứ hai, các tập dữ liệu đa ngôn ngữ hoặc tiếng Việt gần đây như SEA-Spoof [16] và VSASV [19] vẫn chưa kiểm định đồng thời tác động ghép cặp của năm kênh thoại phổ biến tại Việt Nam trước các bộ sinh Zero-Shot hiện đại dựa trên Khớp dòng có điều kiện (CFM) và Mô hình ngôn ngữ âm học (AR LLM Codec). Đề tài VieTrueVoice được triển khai nhằm lấp đầy khoảng trống này thông qua học biểu diễn tự giám sát wav2vec 2.0 tiếng Việt [1], [13] kết hợp mạng đồ thị chú ý không đồng nhất AASIST [9], kèm quy trình kiểm chứng có đối chứng chặt chẽ.",
    )

    add_heading(doc, 3, "1.1.2 Khảo sát người dùng mục tiêu và mốc nghe mù ban đầu")
    add_body(
        doc,
        "Trong Tuần 2 (18/10 – 21/10/2026), tác giả thực hiện phỏng vấn trực tiếp năm phụ huynh và người lớn tuổi trong độ tuổi 48–65 (mã hóa ẩn danh PV01–PV05) thường xuyên sử dụng Zalo, Messenger và cuộc gọi di động. Cuộc phỏng vấn tuân thủ nguyên tắc The Mom Test — chỉ thu thập sự kiện đã xảy ra kèm mốc thời gian và hành động thực tế thay vì câu hỏi giả định. Bảng 1.1 tổng hợp các vấn đề lặp lại từ năm phiếu phỏng vấn; dù cỡ mẫu nhỏ mang tính định tính để định hình tình huống sử dụng, dữ liệu chỉ ra rõ độ trễ lớn của quy trình xác minh thủ công.",
    )
    add_table(
        doc,
        "Bảng 1.1: Tổng hợp các vấn đề lặp lại từ phỏng vấn năm người dùng mục tiêu (18–21/10/2026)",
        ["Vấn đề lặp lại ghi nhận trong phỏng vấn", "Tỷ lệ", "Bằng chứng thực tế (PV01–PV05)"],
        [
            ["Đã từng nhận tin nhắn thoại hoặc cuộc gọi đáng ngờ mạo danh người quen qua kênh nén", "5 / 5", "Cả 5 người đều nhận đoạn thoại dài 6–45 giây qua Zalo, Messenger hoặc mạng di động GSM AMR."],
            ["Không thể xác minh ngay lập tức, buộc phải gọi kiểm tra qua kênh phụ", "5 / 5", "3/5 người gọi lại nhưng bị tắt máy hoặc báo ồn; 4/5 người mất 8–14 phút (trung vị 10 phút) để nhờ người thân kiểm tra."],
            ["Đã chuyển tiền hoặc lộ thông tin nhạy cảm trước khi kịp xác minh", "2 / 5", "PV02 chuyển nhầm 3.000.000 VNĐ chỉ sau 6 phút hoảng loạn; PV04 đọc lộ số căn cước công dân."],
            ["Phải nhờ con cháu nghe giúp và chưa từng tiếp cận công cụ kiểm tra chuyên biệt", "4/5 & 5/5", "4/5 người phụ thuộc con cháu (chờ 7–60 phút); PV05 từng hỏi ChatGPT nhưng không có chức năng phân tích tệp âm thanh."],
        ],
        col_widths_cm=[6.4, 2.0, 7.6],
        center_cols={1},
        source_note="Nguồn: Hồ sơ khảo sát Tuần 2 của đồ án (dữ liệu định tính, cỡ mẫu thuận tiện N = 5).",
    )
    add_body(
        doc,
        "Để xác lập mốc tham chiếu ban đầu cho năng lực phân biệt bằng tai người, đồ án tiến hành phép đo nghe mù (Blind Listening Test) vào ngày 26–27/10/2026 trên sáu người nghe độc lập (P01–P06). Mỗi người nghe đánh giá 12 mẫu thoại thật/giả nén kênh trong danh sách ẩn danh (tổng cộng 72 lượt phán đoán, đối chiếu bằng khóa giải mã riêng). Kết quả lưu tại benchmarks/human_baseline_metrics.csv ghi nhận 25/72 phán đoán sai, tương ứng tỷ lệ quyết định sai 34,72% với khoảng tin cậy Wilson 95% từ 24,75% đến 46,24%, và thời gian đưa ra phán đoán trung vị 5,31 giây (trung bình 5,59 giây). Cần lưu ý về mặt phương pháp luận rằng tỷ lệ lỗi nghe mù phản ánh tỷ lệ phân loại sai trên một bài nghe cố định, trong khi EER của mô hình học sâu được xác định khi quét ngưỡng liên tục trên tập dữ liệu khác và lớn hơn nhiều; do đó mốc 34,72% đóng vai trò bối cảnh thực tiễn về độ khó của bài toán chứ không phải phép trừ cơ học trên cùng phân phối mẫu.",
    )

    add_heading(doc, 3, "1.1.3 Tổng quan các nghiên cứu và giải pháp hiện có")
    add_body(
        doc,
        "Các nghiên cứu chống giả mạo giọng nói hiện đại phát triển qua ba giai đoạn rõ rệt: (1) đặc trưng phổ thủ công như MFCC, LFCC hoặc CQCC kết hợp mô hình hỗn hợp Gauss (GMM) hoặc LCNN; (2) mạng nơ-ron đầu cuối học trực tiếp trên dạng sóng thô như RawNet2 và mạng chú ý đồ thị phổ–thời gian AASIST [9], [10]; và (3) kết hợp các mô hình học tự giám sát quy mô lớn (wav2vec 2.0, WavLM, HuBERT) làm bộ trích xuất đặc trưng đầu vào cho đồ thị AASIST [17]. Trong khi nhánh SSL-AASIST đạt bước nhảy vọt về độ bền trước kênh thoại nén trên ASVspoof 2021 DF/LA, việc ứng dụng trực tiếp vào tiếng Việt vẫn đòi hỏi bộ mã hóa hiểu ngữ âm thanh điệu tiếng Việt và tập huấn luyện phủ đủ các kênh nén OTT thực tế. Bảng 1.2 đối chiếu các nhóm giải pháp hiện có với khoảng trống mà VieTrueVoice hướng tới.",
    )
    add_table(
        doc,
        "Bảng 1.2: So sánh các nhóm giải pháp phát hiện giọng nói giả hiện có",
        ["Nhóm giải pháp", "Ưu điểm nổi bật", "Hạn chế đối với người dùng tiếng Việt", "Nguồn"],
        [
            ["Mô hình nghiên cứu (RawNet2, AASIST, SSL-AASIST)", "Kiến trúc mở, chuẩn hóa đánh giá theo EER và minDCF trên ASVspoof.", "Chưa tối ưu đồng thời 5 kênh nén Zalo/PSTN/GSM tiếng Việt và chưa đóng gói dịch vụ thân thiện.", "[9], [11], [17]"],
            ["ElevenLabs AI Speech Classifier (Web)", "Miễn phí, giao diện kéo-thả tệp âm thanh nhanh.", "Chỉ phát hiện giọng do chính hệ sinh thái ElevenLabs tạo ra; không bao phủ F5-TTS, VieNeu-TTS hay OmniVoice.", "[5]"],
            ["Hiya Deepfake Voice Detector (Tiện ích Chrome)", "Trả điểm 0–100 nhanh (~1 giây) trên trình duyệt máy tính.", "Phụ thuộc tab Chrome desktop; chưa công bố độ đo EER chuẩn trên tiếng Việt qua nén Zalo Opus/AAC.", "[8]"],
            ["Xác minh thủ công (gọi lại / hỏi câu bí mật)", "Không cần cài đặt phần mềm, không tốn chi phí hạ tầng.", "Mất 8–14 phút, dễ thất bại khi kẻ gian tạo áp lực tâm lý hoặc chặn gọi lại.", "PV01–PV05"],
            ["VieTrueVoice (Đề xuất của đồ án)", "Chuyên biệt tiếng Việt qua 5 kênh nén, kiểm chứng chéo Unseen TTS, xử lý RAM bảo mật, hỗ trợ Web và Telegram Bot.", "Còn hạn chế dưới môi trường nhiễu trắng SNR ≤ 10 dB và cần tiếp tục mở rộng nguồn giọng đa vùng miền.", "Đồ án này"],
        ],
        col_widths_cm=[3.8, 4.0, 6.2, 2.0],
        center_cols={3},
    )

    add_heading(doc, 2, "1.2 Nhiệm vụ đồ án")

    add_heading(doc, 3, "1.2.1 Tính cấp thiết và ý nghĩa khoa học – thực tiễn")
    add_body(
        doc,
        "Về tính cấp thiết, thực tế khảo sát cho thấy nạn nhân thường không đủ thời gian xác minh thủ công trong khung 6–10 phút đầu tiên khi nhận tin nhắn đòi chuyển tiền gấp. Về ý nghĩa khoa học, đồ án thiết lập quy trình thực nghiệm có đối chứng chặt chẽ nhằm định lượng hai nguyên lý: mức độ cải thiện độ bền nén kênh thoại khi bổ sung mô phỏng codec và RawBoost vào quá trình huấn luyện SSL-AASIST tiếng Việt, và biên độ suy giảm thực tế khi mô hình đối mặt với công cụ tổng hợp giọng nói chưa từng xuất hiện trong tập huấn luyện. Về ý nghĩa thực tiễn, đồ án hoàn thiện sản phẩm phần mềm chạy cục bộ hoặc trên VPS cấu hình tối giản gồm giao diện Web Forensics (tối đa 3 thao tác) và Bot Telegram xử lý hoàn toàn trong bộ nhớ RAM, không lưu giữ dữ liệu giọng nói sinh trắc học theo đúng yêu cầu của Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 [14].",
    )

    add_heading(doc, 3, "1.2.2 Mục tiêu, câu hỏi nghiên cứu và giả thuyết kiểm chứng")
    add_body(
        doc,
        "Đồ án hướng tới bốn mục tiêu cụ thể: (1) xây dựng bộ dữ liệu giọng thật/giả tiếng Việt đa kênh nén có kiểm soát chất lượng bốn cổng và phân hoạch tách biệt người nói; (2) huấn luyện, hiệu chuẩn và đối chứng mô hình SSL-AASIST tiếng Việt phiên bản chính thức v1.0.0 cùng kiểm chứng lặp lại trên ba seed độc lập; (3) đánh giá định lượng toàn diện qua bốn giao thức P1–P4, thử nghiệm kênh ghép cặp và phân tích giải thích mô hình; và (4) đóng gói hệ thống suy luận FastAPI, WebGL Forensics UI và Telegram Bot kèm kiểm thử tự động CI xanh. Các câu hỏi nghiên cứu và tiêu chí kiểm chứng được chốt tại Bảng 1.3.",
    )
    add_table(
        doc,
        "Bảng 1.3: Câu hỏi nghiên cứu, giả thuyết và tiêu chí kiểm chứng định lượng",
        ["Câu hỏi nghiên cứu", "Giả thuyết kiểm chứng", "Thiết kế đối chứng & Tiêu chí đạt"],
        [
            ["CH1 (Độ bền nén kênh thoại): Huấn luyện có tăng cường nén kênh thoại và RawBoost có giảm sai số trên kênh băng hẹp so với chỉ học âm thanh sạch không?", "H1: Tăng cường nén kênh giúp giảm ít nhất 30% EER tương đối trên tập nén và đưa EER In-domain xuống ≤ 8,0%.", "So sánh nhánh A (sạch), B0 (chỉ codec) và B (codec + RawBoost) trên cùng tập Test W05 (P1); kiểm chứng v1.0.0 trên 24.840 tệp Test Seen (P2)."],
            ["CH2 (Tổng quát hóa công cụ lạ): Mô hình duy trì khả năng phân biệt đến mức nào khi gặp công cụ TTS chưa từng có trong tập huấn luyện?", "H2: Duy trì EER ≤ 15,0% trên công cụ TTS chưa từng thấy (Unseen TTS).", "Cô lập hoàn toàn VieNeu-TTS v3 Turbo khỏi Train/Dev của v1.0.0; đo EER, KTC 95%, APCER, minDCF trên P2 (15 người), P3 (Dev) và P4 (5 tình nguyện viên)."],
            ["Yêu cầu khả dụng & vận hành (NFR-1): Hệ thống có trả kết quả đủ nhanh để hỗ trợ người dùng trong tình huống khẩn cấp không?", "Trung vị thời gian phản hồi ≤ 3,0 giây cho đoạn thoại 3–10 giây.", "Đo lặp 30 lần chuẩn (benchmarks/latency_benchmark.csv), theo dõi nhật ký ẩn danh SHA-256 và đo hiệu năng độc lập CPU/GPU."],
        ],
        col_widths_cm=[4.8, 4.8, 6.4],
    )

    add_heading(doc, 3, "1.2.3 Đối tượng, phạm vi giới hạn, đạo đức sinh trắc học và lộ trình thực hiện")
    add_body(
        doc,
        "Đối tượng nghiên cứu là tín hiệu tiếng nói tiếng Việt dài 3–15 giây (chuẩn hóa xử lý qua cửa sổ 4,0 giây = 64.000 mẫu ở 16 kHz) đi qua năm điều kiện kênh truyền: Clean 16 kHz, Zalo AAC-LC 76 kbps, Zalo Opus 24 kbps, G.711 A-law 64 kbps và AMR-NB 12,2 kbps. Ở phiên bản phát hành v1.0.0, cặp công cụ Seen TTS trong Train/Dev là F5-TTS-Vietnamese và OmniVoice CFM (đối xứng 1:1 với 6.445 tệp), còn công cụ Unseen TTS kiểm định giả thuyết H2 là VieNeu-TTS v3 Turbo; Kokoro-TTS thuộc thử nghiệm khảo sát sớm nhưng bị loại khỏi bộ nghiệm thu vì sử dụng bộ giọng đặt sẵn (preset) thay vì nhân bản giọng ít mẫu theo đúng ngữ cảnh đề tài.",
    )
    add_body(
        doc,
        "Về phạm vi giới hạn, đồ án không thực hiện nhận diện video deepfake, không can thiệp trực tiếp vào tổng đài nhà mạng viễn thông và không nhân bản giọng nói của người không có phiếu đồng ý. Đặc biệt, theo quyết định chốt phạm vi đồ án ngày 11/12/2026, hạng mục thử nghiệm Pilot và ký biên bản nghiệm thu với đơn vị bên ngoài không nằm trong phạm vi thực hiện; thay vào đó, toàn bộ năng lực của hệ thống được thẩm định định lượng thông qua bốn giao thức đánh giá độc lập P1–P4 (gồm năm tình nguyện viên SPK_0003–SPK_0007 cô lập khỏi tập huấn luyện), bộ đánh giá AI Eval 30 tình huống, kiểm chứng huấn luyện toàn tập ba seed và kiểm thử đầu cuối trực tiếp trên giao diện Web và Telegram Bot.",
    )
    add_body(
        doc,
        "Về đạo đức dữ liệu sinh trắc học, đồ án tuân thủ Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 và Nghị định 356/2025/NĐ-CP [14]: toàn bộ sáu tình nguyện viên thu âm đều ký Phiếu đồng ý tách bạch ba mục đích sử dụng và được mã hóa ẩn danh dạng SPK_XXXX; hệ thống xử lý âm thanh trực tiếp trong RAM (io.BytesIO và đường ống FFmpeg), xóa hủy bộ đệm ngay sau khi suy luận và chỉ lưu mã băm SHA-256 trong nhật ký kỹ thuật; dữ liệu giọng nói gốc của tình nguyện viên được cam kết tiêu hủy vĩnh viễn sau khi bảo vệ đồ án. Bảng 1.4 tóm tắt hai chỉ số thành công Trước–Sau và Bảng 1.5 tóm lược lộ trình 9 tuần phát triển của đồ án.",
    )
    add_table(
        doc,
        "Bảng 1.4: Hai chỉ số thành công cốt lõi Trước – Sau của đồ án VieTrueVoice",
        ["Chỉ số thành công", "Cách đo chuẩn hóa", "Mốc Trước (Tuần 2)", "Mục tiêu & Kết quả đạt được (v1.0.0)"],
        [
            ["1. Tỷ lệ lỗi phân loại (EER)", "Mốc người nghe dùng tỷ lệ sai; mô hình dùng EER trên tập thật/giả nén đa kênh.", "34,72% lỗi nghe mù (72 lượt, 6 người; KTC Wilson 95% [24,75%; 46,24%]).", "Đích ≤ 8% In-domain, ≤ 15% Unseen. Đạt 5,32% EER Test Seen (24.840 tệp) và 11,82%–11,29% EER Unseen VieNeu."],
            ["2. Thời gian phản hồi phân tích (Latency)", "Bấm giờ từ lúc tải tệp đoạn thoại 3–10 giây đến khi trả nhãn và độ tin cậy.", "5,31 giây (nghe tai trực tiếp); 8–14 phút (gọi xác minh thủ công).", "Đích trung vị ≤ 3,0 giây. Đạt trung vị 1,101s (30 lượt chuẩn API), 0,5717s (299 lượt nhật ký cục bộ), 41,4 ms trên GPU."],
        ],
        col_widths_cm=[3.2, 3.8, 4.2, 4.8],
    )
    add_table(
        doc,
        "Bảng 1.5: Tiến trình phát triển và đóng góp kỹ thuật từ Tuần 1 đến Tuần 10 và đợt v1.0",
        ["Tuần", "Công việc trọng tâm đã hoàn thành", "Đóng góp vào hệ thống hoàn chỉnh"],
        [
            ["W01", "Xác định bài toán, rủi ro lừa đảo giọng giả và chốt phạm vi đề tài.", "Khóa định vị sản phẩm, giả thuyết CH1–CH2 và cấu trúc kho mã nguồn."],
            ["W02", "Phỏng vấn 5 người dùng (PV01–PV05) và đo mốc nghe mù 72 lượt.", "Thiết lập mốc Trước (34,72% lỗi, 5,31s nghe tai, 8–14 phút gọi xác minh)."],
            ["W03", "Thiết kế kiến trúc C4, ghi nhận 3 ADR và hoàn thiện tiền xử lý TDD.", "Chuẩn hóa giải mã RAM, Repeat Padding 64k, RawBoost và nén codec."],
            ["W04", "Xây dựng luồng sinh kép F5-TTS/VieNeu, bộ lọc 4 cổng và chia tập.", "Đặt nền móng phân hoạch tách người nói, ghép cặp codec và dò shortcut."],
            ["W05", "Huấn luyện đối chứng LFCC+GMM và 3 nhánh SSL-AASIST (A, B0, B).", "Chứng minh H1 (giảm 40,46%–47,55% EER); phát hiện ca ngoại lai giọng trầm."],
            ["W06", "Xây dựng FastAPI, Bot Telegram, đa cửa sổ và bộ AI Eval 30 ca.", "Chuẩn hóa ngưỡng θ = 0, suy luận 1 forward pass và bộ đo độ trễ SHA-256."],
            ["W07", "Chuyển sang giao diện WebGL Forensics (/), mở rộng 15 SPK và hiệu chuẩn.", "Khắc phục WebRTC Noise-Gate, giới thiệu Asymmetric Veto và vùng BORDERLINE."],
            ["W08", "Sinh đối xứng 6.445 tệp OmniVoice, huấn luyện V8.1/v1.0.0, hiệu chuẩn T=6,0.", "Đạt checkpoint phát hành Dynamic Weighted CE (B_ce), kho Voice_Final 103.189 tệp và tối ưu VPS."],
            ["W09", "Kiểm chứng huấn luyện toàn tập 3 seed (9 epoch), đo CPU/GPU và kiểm thử Web/Bot.", "Cung cấp đầy đủ log epoch, phân tích độ nhạy văn bản, XAI và hồ sơ tái lập."],
            ["W10", "Triển khai công khai 0đ (Vercel + Modal + Private HF Hub), 5 mẫu VIVOS, 12 slide HUTECH.", "Khóa công khai CASE 01–02 & Tab Kiểm định; đóng gói hồ sơ và video demo 3p28s."],
            ["v1.0", "Mở trần 14.932 bản Clean 4/4 (74.660 dòng 5 kênh) và Ablation Study 4 mô hình.", "Chốt ứng viên B_ce giảm Unseen VieNeu EER 18,93% → 11,29% (−7,64 pp), 416 pytest xanh."],
        ],
        col_widths_cm=[1.5, 7.3, 7.2],
        center_cols={0},
        font_size=10.5,
    )

    add_heading(doc, 2, "1.3 Cấu trúc đồ án")
    add_body(
        doc,
        "Ngoài các phần mở đầu, danh mục, tài liệu tham khảo và phụ lục, nội dung chính của đồ án được tổ chức thành bốn chương logic xuyên suốt từ lý thuyết đến thực nghiệm:",
    )
    add_bullet(doc, "Chương 1. Tổng quan: ", "Trình bày bối cảnh lừa đảo giọng nói giả qua kênh thoại nén, kết quả khảo sát người dùng mục tiêu, mốc nghe mù ban đầu, tổng quan giải pháp hiện có, câu hỏi nghiên cứu, giả thuyết kiểm chứng và phạm vi đồ án.")
    add_bullet(doc, "Chương 2. Cơ sở lý thuyết: ", "Phân tích bản chất âm học của hai trường phái TTS hiện đại, cơ chế lệch miền do năm chuẩn nén thoại, quy trình tạo dữ liệu bốn cổng và chống rò rỉ, kiến trúc SSL-AASIST đo trực tiếp trên checkpoint phát hành, hàm mất mát AM-Softmax, nội suy Dynamic Weighted CE (B_ce), suy luận đa cửa sổ Consensus Asymmetric Veto, hiệu chuẩn Platt T = 6,0 và các độ đo sinh trắc học.")
    add_bullet(doc, "Chương 3. Kết quả thực nghiệm: ", "Mô tả thiết kế kiến trúc hệ thống C4, cài đặt kho dữ liệu 103.189 tệp, giao diện WebGL Forensics, Bot Telegram, tối ưu triển khai VPS và bảo mật DevSecOps; báo cáo toàn diện kết quả kiểm thử TDD/AI Eval, đối chứng bốn giao thức P1–P4, thử nghiệm 16 điều kiện kênh–nhiễu, giải thích mô hình XAI, kiểm chứng huấn luyện toàn tập ba seed (11/12/2026), hiệu năng CPU/GPU và dự toán chi phí AWS.")
    add_bullet(doc, "Chương 4. Kết luận và kiến nghị: ", "Tổng hợp kết luận trực tiếp cho hai câu hỏi nghiên cứu CH1 và CH2, nêu rõ các đóng góp kỹ thuật, chỉ ra trung thực các hạn chế cùng mối đe dọa độ giá trị và đề xuất hướng phát triển tiếp theo.")


# ---------------------------------------------------------------------------
# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT
# ---------------------------------------------------------------------------
def build_chapter_2(doc: docx.Document) -> None:
    add_heading(doc, 1, "CHƯƠNG 2. CƠ SỞ LÝ THUYẾT")

    add_heading(doc, 2, "2.1 Tổng hợp giọng nói tiếng Việt và bài toán chống giả mạo qua kênh nén")

    add_heading(doc, 3, "2.1.1 Các trường phái tổng hợp giọng nói ít mẫu (Zero-Shot TTS)")
    add_body(
        doc,
        "Các hệ thống nhân bản giọng nói tiếng Việt thế hệ mới có khả năng sao chép âm sắc, cao độ và nhịp điệu của một người nói chưa từng thấy chỉ từ một đoạn tham chiếu 3,5–7,5 giây. Về mặt nguyên lý sinh tín hiệu, các công cụ sử dụng trong đồ án đại diện cho hai trường phái kiến trúc cốt lõi khác biệt nhau về cơ chế tạo phổ và các dấu vết vi mô để lại trong dạng sóng:",
    )
    add_bullet(
        doc,
        "Trường phái Khớp dòng có điều kiện (Conditional Flow Matching – CFM), đại diện là F5-TTS-Vietnamese và OmniVoice CFM: ",
        "Thay vì sinh từng khung theo kiểu tự hồi quy chậm, mô hình học một trường vector vận tốc phụ thuộc thời gian nhằm biến đổi phân phối nhiễu Gauss chuẩn N(0, I) thành biểu diễn phổ Mel hoặc không gian ẩn giọng nói đích qua tích phân phương trình vi phân thường (ODE) trong 16–32 bước, sau đó tái tạo sóng âm bằng bộ giải mã Vocos hoặc bộ giải mã liên tục 24 kHz. Nhờ duy trì quỹ đạo biến đổi liên tục, nhóm CFM đạt độ tự nhiên và độ giống giọng rất cao; tuy nhiên, việc giải ODE hữu hạn bước thường gây hiệu ứng làm mượt phổ quá mức (spectral oversmoothing) ở dải cao tần trên 4 kHz và làm suy giảm vi biến thiên pha ngẫu nhiên vốn có của thanh quản người thật.",
    )
    add_bullet(
        doc,
        "Trường phái Mô hình ngôn ngữ kết hợp bộ mã hóa âm học rời rạc (Autoregressive LLM Codec), đại diện là VieNeu-TTS v3 Turbo: ",
        "Tín hiệu âm thanh tham chiếu được lượng tử hóa thành chuỗi mã rời rạc đa tầng thông qua mạng Lượng tử hóa vector phần dư (RVQ / NeuCodec). Một mô hình ngôn ngữ tự hồi quy (nền tảng Qwen LLM) dự đoán chuỗi token âm học tương ứng với văn bản tiếng Việt rồi tái tạo sóng âm trực tiếp ở tần số lấy mẫu 48 kHz. Nhánh này tái tạo rất tốt đường nét sáu thanh điệu tiếng Việt, nhưng quá trình lượng tử hóa rời rạc ở các tầng mã hóa sâu để lại sai số lượng tử đặc trưng trong phổ điều chế và làm thay đổi tỷ số hài âm/nhiễu ở các phụ âm xát vô thanh.",
    )

    add_heading(doc, 3, "2.1.2 Bài toán chống giả mạo (Anti-Spoofing) và hiện tượng lệch miền nén kênh")
    add_body(
        doc,
        "Trong hệ sinh thái xử lý tiếng nói, bài toán chống giả mạo (Spoofing Countermeasure – CM) cần được phân biệt rõ với nhận dạng tiếng nói (ASR — trích xuất nội dung văn bản) và xác minh người nói (ASV — xác định hai đoạn thoại có cùng danh tính hay không). Một bộ phát hiện giọng giả chỉ giải bài toán phân loại nhị phân trên bản chất nguồn phát sinh tín hiệu: liệu sóng âm đầu vào bắt nguồn từ cơ quan phát âm sinh học của con người (nhãn 1 — BONA_FIDE) hay được tạo bởi thuật toán tổng hợp hoặc biến đổi giọng (nhãn 0 — SPOOF) [11]. Do đó, nhãn đầu ra mô tả tính chân thực của tín hiệu âm học chứ không thay thế bước xác minh danh tính pháp lý hay tính đúng đắn của nội dung lời nói.",
    )
    add_body(
        doc,
        "Khi đoạn thoại được truyền qua mạng viễn thông hoặc ứng dụng nhắn tin OTT tại Việt Nam, tín hiệu phải trải qua mã hóa nén mất mát. Bảng 2.1 trình bày đặc tính kỹ thuật của năm điều kiện kênh truyền được chuẩn hóa trong VieTrueVoice. Thực nghiệm phân tích tín hiệu trên kho dữ liệu của đồ án chứng minh hai tác động vật lý nghiêm trọng: (1) trên kênh băng hẹp 8 kHz (G.711 A-law và AMR-NB), toàn bộ năng lượng hài âm phía trên 3,4 kHz bị cắt bỏ hoàn toàn, làm phương sai phân phối mạo danh tăng từ 0,0875 lên 0,1011 và khiến chỉ số phân tách d' giảm 22,8% trên G.711 (từ 5,21 xuống 4,02) và giảm 25,5% trên AMR-NB (xuống 3,89), đồng thời gây hiện tượng dịch chuyển ngưỡng lên trên (Narrowband Upward Shift) đẩy ngưỡng FAR 1% từ 0,4800 lên 0,5958 và 0,6195; (2) trên kênh nén hiện đại Zalo AAC-LC 76 kbps và Zalo Opus 24 kbps [18], phép biến đổi MDCT và mô hình tâm thính học (psychoacoustic masking) che lấp nhiều dấu vết méo hài vi mô của vocoder, tạo ra thách thức lệch miền (Codec Domain Shift) rõ rệt nếu mô hình chỉ học trên bản thu phòng thu sạch.",
    )
    add_table(
        doc,
        "Bảng 2.1: Đặc tả năm điều kiện kênh thoại nén chuẩn hóa trong hệ thống VieTrueVoice",
        ["Mã kênh truyền", "Chuẩn nén & Container", "Tần số & Bitrate", "Băng thông hiệu dụng & Đặc trưng suy hao"],
        [
            ["clean_16khz", "PCM 16-bit không nén (.wav)", "16 kHz · 256 kbps", "0–8,0 kHz đầy đủ; giữ nguyên cấu trúc formant và cao tần làm mốc chuẩn."],
            ["aac_zalo_76k", "AAC-LC (.m4a, Profile A Zalo)", "48 kHz → 16 kHz · ~76 kbps", "Biến đổi MDCT và lọc tâm thính học; xuất hiện pre-echo nhẹ quanh biên âm nổ."],
            ["opus_zalo_24k", "Opus (.ogg, Profile B Zalo)", "16/48 kHz · 24 kbps", "Lai ghép SILK + CELT theo chuẩn RFC 6716; làm phẳng chi tiết phổ cao tần."],
            ["g711_alaw", "G.711 A-law (PSTN / VoIP)", "8 kHz → 16 kHz · 64 kbps", "Lọc thông dải 300–3.400 Hz và nén logarit; cắt sạch năng lượng trên 3,4 kHz."],
            ["amr_nb", "AMR-NB (Di động 2G/3G GSM)", "8 kHz → 16 kHz · 12,2 kbps", "Mã hóa dự đoán tuyến tính ACELP tốc độ thấp; biến dạng hài mạnh nhất."],
        ],
        col_widths_cm=[2.8, 3.8, 3.4, 6.0],
    )

    add_heading(doc, 2, "2.2 Chuẩn bị dữ liệu, kiểm soát chất lượng và chuẩn hóa tín hiệu")

    add_heading(doc, 3, "2.2.1 Nguồn dữ liệu, phân hoạch chống rò rỉ và bộ kiểm định 4 cổng")
    add_body(
        doc,
        "Hệ thống kết hợp ba nguồn giọng thật tiếng Việt có giấy phép hợp lệ: tập phòng thu VIVOS (65 người nói, CC BY-NC-SA 4.0), tập thu cộng đồng đa thiết bị Mozilla Common Voice 8.0 tiếng Việt (419 người nói, 22,97 giờ, CC0 1.0) và sáu tình nguyện viên thu âm trực tiếp có Phiếu đồng ý. Nhằm ngăn chặn học đường tắt từ nền âm thanh khác nhau, mọi tệp của từng người nói được phân hoạch chặt chẽ theo ba vai trò không giao nhau: tập ứng viên tham chiếu ref (dải vàng 3,5–7,5 giây, tắt ghép nối allow_stitching=False để tránh khoảng lặng nhân tạo làm gãy token âm học), tập đăng ký sinh trắc enroll (K = 4 câu sạch tính vector tâm giọng ECAPA-TDNN chuẩn hóa L2) và tập đánh giá eval. Vector tâm giọng của người nói được xác định theo công thức (2.1):",
    )
    add_equation(
        doc,
        omml_sub(omml_r("e", bold=True), omml_r("enroll", normal=True))
        + omml_r(" = ", normal=True)
        + omml_frac(
            omml_nary(omml_r("i") + omml_r(" = 1", normal=True), omml_r("4", normal=True), omml_sub(omml_r("e", bold=True), omml_r("i"))),
            omml_sub(
                omml_delim(
                    omml_nary(omml_r("i") + omml_r(" = 1", normal=True), omml_r("4", normal=True), omml_sub(omml_r("e", bold=True), omml_r("i"))),
                    beg="‖",
                    end="‖",
                ),
                omml_r("2", normal=True),
            ),
        ),
        "2.1",
        "Trong đó e<sub>i</sub> ∈ ℝ<sup>192</sup> là vector đặc trưng người nói trích xuất từ mô hình SpeechBrain spkrec-ecapa-voxceleb cho câu đăng ký thứ i, và ‖·‖<sub>2</sub> là chuẩn Euclid.",
    )
    add_body(
        doc,
        "Mọi mẫu giọng giả sinh ra đều phải vượt qua bộ lọc chất lượng tự động bốn cổng (MultiGateEvaluator) kèm cơ chế tự thử lại đa seed (seed 100, 200, 300) như mô tả tại Bảng 2.2. Riêng Cổng 4 đánh giá ngữ điệu thuần âm học dựa trên thuật toán YIN trích xuất đường cao độ F<sub>0</sub> trên dải [65 Hz; 400 Hz] với độ lệch tương đối theo công thức (2.2):",
    )
    add_equation(
        doc,
        omml_r("Δ", normal=True)
        + omml_sub(omml_r("F"), omml_r("0", normal=True))
        + omml_r(" = ", normal=True)
        + omml_frac(
            omml_delim(
                omml_sub(omml_r("F"), omml_r("0,synth", normal=True))
                + omml_r(" − ", normal=True)
                + omml_sub(omml_r("F"), omml_r("0,ref", normal=True)),
                beg="|",
                end="|",
            ),
            omml_sub(omml_r("F"), omml_r("0,ref", normal=True)),
        )
        + omml_r(" ≤ 0,30", normal=True),
        "2.2",
        "Trong đó F<sub>0,synth</sub> và F<sub>0,ref</sub> lần lượt là tần số cơ bản trung vị (Hz) của đoạn thoại tổng hợp và đoạn tham chiếu gốc của cùng người nói.",
    )
    add_table(
        doc,
        "Bảng 2.2: Điều kiện kiểm định chất lượng bốn cổng đối với mẫu giọng giả",
        ["Cổng kiểm định", "Công cụ đo", "Ngưỡng chấp nhận bắt buộc"],
        [
            ["Cổng 1. Nội dung (ASR)", "wav2vec2-base-vietnamese-250h", "WER ≤ 15% và CER ≤ 8% trên văn bản chuẩn hóa; loại bỏ hoàn toàn ca mất chữ nghiêm trọng."],
            ["Cổng 2. Âm sắc người nói", "ECAPA-TDNN (192 chiều)", "Độ tương đồng Cosine với e<sub>enroll</sub> đạt ngưỡng thích ứng theo người nói (sàn 0,4905; trần 0,62)."],
            ["Cổng 3. Tính toàn vẹn tín hiệu", "Kiểm tra số học PCM", "Không chứa NaN/Inf; thời lượng ≥ 1,0 giây; RMS ≥ 0,01; biên độ đỉnh ≤ 0,999 (headroom ≤ 0,95)."],
            ["Cổng 4. Ngữ điệu & thanh điệu", "YIN F<sub>0</sub> (65–400 Hz)", "Độ lệch ΔF<sub>0</sub> ≤ 0,30; biến thiên hệ số phân tán |ΔCV<sub>F0</sub>| ≤ 0,12; bước nhảy > 25 Hz ≤ 0,18; điểm ≥ 0,65."],
        ],
        col_widths_cm=[3.8, 4.4, 7.8],
    )
    add_body(
        doc,
        "Trong quản trị phân hoạch Train/Dev/Test, đồ án áp dụng nguyên tắc tách biệt người nói (Speaker-Disjoint), liên kết đồng bộ các biến thể nén của cùng câu gốc qua khóa base_utt và tách biệt quy trình chuẩn hóa văn bản (hàm normalize_for_eval chỉ dùng cho Gate 1 và khử trùng lặp, giữ nguyên văn bản thô cho prompt TTS). Đối chiếu kiểm toán trực tiếp ba tệp manifest phát hành phiên bản v1.0.0 vào ngày 11/12/2026 cho kết quả tại Bảng 2.3: hoàn toàn không có sự rò rỉ về người nói, đường dẫn tệp hay khóa base_utt (0 trùng lặp), nhưng vẫn tồn tại 15 câu chuẩn hóa trùng giữa Train–Dev, 38 câu giữa Train–Test (trong đó 10 câu có dòng vai trò eval ở Test) và 3 câu giữa Dev–Test. Sự minh bạch này cho phép đồ án thiết kế phép kiểm định độ nhạy loại bỏ toàn bộ câu trùng trong Chương 3 nhằm xác minh kết quả đánh giá không bị sai lệch bởi nội dung văn bản.",
    )
    add_table(
        doc,
        "Bảng 2.3: Kết quả kiểm toán chống rò rỉ trực tiếp trên ba manifest phát hành v1.0.0 (11/12/2026)",
        ["Cặp phân hoạch đối chiếu", "Trùng người nói", "Trùng đường dẫn", "Trùng base_utt", "Trùng câu chuẩn hóa"],
        [
            ["Train (98.918) – Dev (11.401)", "0", "0", "0", "15"],
            ["Train (98.918) – Test (15.980)", "0", "0", "0", "38 (10 câu ở eval)"],
            ["Dev (11.401) – Test (15.980)", "0", "0", "0", "3"],
        ],
        col_widths_cm=[5.6, 2.5, 2.6, 2.5, 2.8],
        center_cols={1, 2, 3, 4},
        source_note="Nguồn: out/bao_cao_tong_hop/results/retraining_full/dataset.json (kiểm tra trên toàn bộ vai trò ref, enroll, eval).",
    )

    add_heading(doc, 3, "2.2.2 Đường ống tiền xử lý tín hiệu, nối lặp và tăng cường dữ liệu")
    add_body(
        doc,
        "Nhằm ngăn ngừa bộ nạp bị đánh lừa bởi tệp đổi đuôi (chẳng hạn tệp .m4a từ Zalo đổi đuôi thành .wav) và đảm bảo nguyên tắc không ghi tệp âm thanh ra đĩa cứng, module audio_loader.py nhận diện định dạng thuần túy dựa trên chuỗi byte đầu tệp (Magic Bytes: RIFF/WAVE, OggS, fLaC, ID3, box ftyp và #!AMR), giải mã qua SoundFile hoặc đường ống FFmpeg pipe:0 → pipe:1 trực tiếp trên bộ nhớ RAM để xuất sóng âm đơn kênh (Mono) ở tần số lấy mẫu 16.000 Hz.",
    )
    add_body(
        doc,
        "Để triệt tiêu học đường tắt từ khoảng lặng đầu/cuối tự nhiên khác biệt giữa giọng thật và giọng tổng hợp, pipeline chuẩn bị dữ liệu tính năng lượng RMS trên khung 512 mẫu (bước 160 mẫu) và cắt bỏ phần biên dưới ngưỡng phân vị thứ 20 theo công thức (2.3), kết hợp chuẩn hóa độ to EBU R128 (−23 LUFS) và tắt hoàn toàn watermark âm học. Trước khi đưa vào khối front-end mạng, mỗi cửa sổ đầu vào được cố định đúng L = 64.000 mẫu (4,0 giây ở 16 kHz) và chuẩn hóa biên độ Z-score theo công thức (2.4):",
    )
    add_equation(
        doc,
        omml_sub(omml_r("τ"), omml_r("sil", normal=True))
        + omml_r(" = ", normal=True)
        + omml_sub(omml_r("P"), omml_r("20", normal=True))
        + omml_delim(
            omml_r("RMS", normal=True)
            + omml_delim(
                omml_r("x")
                + omml_r("; ", normal=True)
                + omml_sub(omml_r("N"), omml_r("frame", normal=True))
                + omml_r(" = 512, ", normal=True)
                + omml_r("H")
                + omml_r(" = 160", normal=True)
            )
        ),
        "2.3",
        "Trong đó τ<sub>sil</sub> là ngưỡng năng lượng cắt khoảng lặng đầu/cuối và P<sub>20</sub> là hàm lấy phân vị thứ 20.",
    )
    add_equation(
        doc,
        omml_sub(omml_r("x"), omml_r("norm", normal=True))
        + omml_delim(omml_r("n"), beg="[", end="]")
        + omml_r(" = ", normal=True)
        + omml_frac(
            omml_r("x") + omml_delim(omml_r("n"), beg="[", end="]") + omml_r(" − ", normal=True) + omml_sub(omml_r("μ"), omml_r("x")),
            omml_sqrt(omml_subsup(omml_r("σ"), omml_r("x"), omml_r("2", normal=True)) + omml_r(" + ", normal=True) + omml_r("ε")),
        )
        + omml_r(",     ", normal=True)
        + omml_r("ε")
        + omml_r(" = ", normal=True)
        + omml_sup(omml_r("10", normal=True), omml_r("−7", normal=True)),
        "2.4",
        "Trong đó x[n] là biên độ mẫu thứ n trong cửa sổ 64.000 mẫu, μ<sub>x</sub> và σ<sub>x</sub><sup>2</sup> là trung bình và phương sai của chính cửa sổ đó.",
    )
    add_body(
        doc,
        "Đối với các đoạn thoại ngắn hơn 4,0 giây, hệ thống sử dụng kỹ thuật nối lặp tuần hoàn Repeat Padding (lặp lại chính tín hiệu bằng np.tile rồi cắt đúng 64.000 mẫu) thay cho đệm số 0 (Zero-Padding). Lý do kỹ thuật cốt lõi là đệm số 0 tạo ra một vách đứt gãy năng lượng đột ngột ở cuối đoạn, dễ trở thành tín hiệu giả dẫn hướng sai lệch cho các tầng tích chập 1D và mạng đồ thị thời gian (Hình 2.1). Khi huấn luyện nhánh chống lệch miền, tập dữ liệu được kết hợp với mô phỏng năm biến thể codec cùng thuật toán tăng cường miền thời gian RawBoost (áp dụng trực tuyến trên dòng giọng thật với nhiễu cộng tính phụ thuộc tín hiệu ISD, nhiễu xung độc lập SSI và lọc tích chập tuyến tính/phi tuyến LnL) [17]. Ngoài ra, đối với bản ghi micro trình duyệt và tin nhắn thoại điện thoại bị bộ triệt ồn phần cứng (WebRTC / OS Noise-Gate) cắt phẳng khoảng nghỉ về đúng 0, hệ thống xử lý tách biệt: tắt hoàn toàn các bộ lọc khử ồn phía trình duyệt Web và áp dụng micro comfort dither chuẩn RFC 3389 (σ = 0,0012, khoảng −58 dBFS) riêng cho nhánh message.voice trên Bot Telegram để khôi phục liên tục sàn nhiễu tự nhiên.",
    )
    add_figure(
        doc,
        ASSETS / "w09_img03.png",
        "Hình 2.1: (A) Kỹ thuật nối lặp Repeat Padding bảo toàn liên tục phổ so với Zero-Padding; (B) Băng thông hiệu dụng của năm kênh truyền chuẩn hóa",
        max_width_cm=15.4,
        max_height_cm=6.2,
    )

    add_heading(doc, 2, "2.3 Biểu diễn âm thanh và kiến trúc mạng SSL-AASIST")

    add_heading(doc, 3, "2.3.1 So sánh đặc trưng phổ thủ công (LFCC + GMM) và học tự giám sát wav2vec 2.0")
    add_body(
        doc,
        "Mô hình cơ sở truyền thống (Baseline) trong đồ án sử dụng 60 hệ số phổ tần tuyến tính LFCC (20 hệ số tĩnh, 20 đạo hàm bậc một delta và 20 đạo hàm bậc hai delta-delta ở 16 kHz) kết hợp hai mô hình hỗn hợp Gauss (GMM) độc lập có 512 thành phần hiệp phương sai đường chéo cho hai lớp thật và giả. Điểm phân loại của một đoạn thoại gồm T khung được tính bằng tỷ số log-likelihood trung bình (LLR) theo công thức (2.5):",
    )
    add_equation(
        doc,
        omml_sub(omml_r("s"), omml_r("LLR", normal=True))
        + omml_delim(omml_r("X"))
        + omml_r(" = ", normal=True)
        + omml_frac(omml_r("1", normal=True), omml_r("T"))
        + omml_nary(
            omml_r("t") + omml_r(" = 1", normal=True),
            omml_r("T"),
            omml_delim(
                omml_r("log ", normal=True)
                + omml_r("P")
                + omml_delim(omml_sub(omml_r("x"), omml_r("t")) + omml_r(" | ", normal=True) + omml_sub(omml_r("θ"), omml_r("bona", normal=True)))
                + omml_r(" − ", normal=True)
                + omml_r("log ", normal=True)
                + omml_r("P")
                + omml_delim(omml_sub(omml_r("x"), omml_r("t")) + omml_r(" | ", normal=True) + omml_sub(omml_r("θ"), omml_r("spoof", normal=True))),
                beg="[",
                end="]",
            ),
        ),
        "2.5",
        "Trong đó x<sub>t</sub> ∈ ℝ<sup>60</sup> là vector LFCC tại khung thời gian t; θ<sub>bona</sub> và θ<sub>spoof</sub> là tập tham số GMM của lớp giọng thật và lớp giọng giả.",
    )
    add_body(
        doc,
        "Nhược điểm căn bản của MFCC và LFCC là phép biến đổi phổ biên độ |X(t, f)| loại bỏ hoàn toàn thông tin góc pha φ(t, f) — nơi các bộ vocoder hiện đại để lại dấu vết tái tạo pha rõ nhất. Khi tín hiệu đi qua kênh băng hẹp 8 kHz, dải tần trên 3,4 kHz bị xóa làm baseline LFCC+GMM suy sụp nặng. Ngược lại, wav2vec 2.0 [1] học biểu diễn tự giám sát trực tiếp từ sóng âm thô bằng cách che ngẫu nhiên các vị trí trong chuỗi đặc trưng tiềm ẩn rồi giải bài toán học tương phản (contrastive learning). VieTrueVoice kế thừa bộ mã hóa tiền huấn luyện trên 250 giờ tiếng nói tiếng Việt (nguyenvulebinh/wav2vec2-base-vietnamese-250h [13]), loại bỏ tầng giải mã ký tự CTC và giữ nguyên toàn bộ bộ mã hóa ngữ cảnh để bảo tồn tri thức thanh điệu cũng như vi cấu trúc pha. Bảng 2.4 tóm tắt sự khác biệt giữa hai cách tiếp cận.",
    )
    add_table(
        doc,
        "Bảng 2.4: So sánh đặc trưng phổ thủ công LFCC + GMM và học biểu diễn tự giám sát SSL-AASIST",
        ["Tiêu chí kỹ thuật", "Đặc trưng thủ công (LFCC + GMM)", "Học tự giám sát SSL-AASIST (VieTrueVoice)"],
        [
            ["Đầu vào và thông tin pha", "Phổ biên độ STFT 60 chiều (loại bỏ góc pha φ).", "Sóng âm thô 16 kHz (64.000 mẫu), giữ nguyên vi cấu trúc pha."],
            ["Khả năng thích ứng băng hẹp 8 kHz", "Suy giảm nặng khi dải tần trên 3,4 kHz bị cắt bỏ.", "12 tầng Transformer mô hình hóa ngữ cảnh toàn cục, giữ EER 4,88%–6,11% trên P2."],
            ["Quan hệ phổ – thời gian", "Giả định độc lập khung qua GMM đường chéo.", "Đồ thị chú ý không đồng nhất HS-GAL kết nối đồng thời nút đặc trưng và nút thời gian."],
            ["Tri thức ngôn ngữ tiếng Việt", "Không có; phụ thuộc hoàn toàn dữ liệu có nhãn.", "Kế thừa biểu diễn thanh điệu tiếng Việt từ 250 giờ tiền huấn luyện."],
        ],
        col_widths_cm=[3.8, 5.6, 6.6],
    )

    add_heading(doc, 3, "2.3.2 Đường truyền xuôi và mạng đồ thị chú ý không đồng nhất AASIST")
    add_body(
        doc,
        "Kiến trúc của bản phát hành v1.0.0 được kiểm tra trực tiếp bằng một lượt truyền xuôi trên chính tệp trọng số out/v095_expanded/B_ce/best_model.pt nhằm xác nhận từng kích thước tensor (Hình 2.2) và số lượng tham số chính xác (Bảng 2.5). Tín hiệu sóng âm đầu vào kích thước [B, 64.000] đi qua bảy tầng tích chập 1D (512 kênh mỗi tầng, kích thước nhân [10, 3, 3, 3, 3, 2, 2] và bước nhảy [5, 2, 2, 2, 2, 2, 2]). Với tích bước nhảy bằng 320 mẫu (tương đương khung 20 ms ở 16 kHz), một cửa sổ 4,0 giây tạo ra chuỗi 199 khung đưa qua 12 tầng Context Transformer (12 đầu chú ý, chiều ẩn 768, tầng truyền thẳng 3.072 chiều; tắt SpecAugment nội bộ và LayerDrop), xuất ma trận đặc trưng ngữ cảnh [B, 199, 768].",
    )
    add_figure(
        doc,
        ASSETS / "full_img02.png",
        "Hình 2.2: Đường truyền xuôi và kích thước tensor đo trực tiếp trên checkpoint phát hành v1.0.0",
        max_width_cm=15.2,
        max_height_cm=6.8,
    )
    add_body(
        doc,
        "Ở nhánh back-end Compact AASIST [9], chuỗi đặc trưng [B, 199, 768] được chiếu tuyến tính về 128 chiều, chuyển vị thành bản đồ 2D [B, 1, 128, 199], gộp cực đại 3×3 rồi đi qua hai khối tích chập dư 2D (ResBlock2d: 1 → 64 → 128 kênh với BatchNorm2d, hàm kích hoạt SELU và kết nối tắt), thu được bản đồ kích thước [B, 128, 42, 66]. Từ bản đồ này, phép gộp cực đại theo trị tuyệt đối dọc trục thời gian tạo 42 nút đặc trưng ẩn (đồ thị G<sub>s</sub>), còn gộp dọc trục đặc trưng tạo 66 nút thời gian (đồ thị G<sub>t</sub>). Hai tầng Graph Attention (GAT) độc lập chiếu mỗi nút về 64 chiều rồi chuyển vào một tầng chú ý dị thể HS-GAL học đồng thời ba loại tương tác: cùng miền đặc trưng, cùng miền thời gian và chéo đặc trưng–thời gian, hội tụ thông tin qua một nút tổng hợp Master Node học được. Tầng đọc đầu ra (Readout) ghép nối hai vector gộp cực đại, hai vector gộp trung bình của hai nhánh và vector Master Node thành embedding 320 chiều; sau lớp dropout 0,2, lớp tuyến tính cuối trả về hai điểm logit [z<sub>spoof</sub>, z<sub>bonafide</sub>]. Điểm phân loại thô của mỗi cửa sổ được định nghĩa theo công thức (2.6):",
    )
    add_equation(
        doc,
        omml_sub(omml_r("s"), omml_r("i"))
        + omml_r(" = ", normal=True)
        + omml_sub(omml_r("z"), omml_r("i"))
        + omml_delim(omml_r("bonafide", normal=True))
        + omml_r(" − ", normal=True)
        + omml_sub(omml_r("z"), omml_r("i"))
        + omml_delim(omml_r("spoof", normal=True)),
        "2.6",
        "Trong đó s<sub>i</sub> > 0 nghiêng về giọng thật (BONA_FIDE) và s<sub>i</sub> < 0 nghiêng về giọng giả (SPOOF).",
    )
    add_table(
        doc,
        "Bảng 2.5: Phân rã chính xác 94.830.662 tham số học được của checkpoint v1.0.0",
        ["Thành phần kiến trúc", "Cấu hình / Kích thước tầng", "Số tham số", "Tỷ trọng (%)"],
        [
            ["Bộ mã hóa SSL (wav2vec 2.0)", "7 tầng Conv1D + 12 tầng Transformer (d = 768)", "94.371.712", "99,52%"],
            ["Tầng chiếu đặc trưng (Projection)", "Tuyến tính 768 → 128", "98.432", "0,10%"],
            ["Chuẩn hóa đầu back-end", "BatchNorm2d (1 kênh)", "2", "< 0,01%"],
            ["Hai khối dư 2D (ResBlock2d)", "1 → 64 → 128 kênh (kernel 3×3, SELU)", "267.970", "0,28%"],
            ["GAT đặc trưng & GAT thời gian", "128 → 64 chiều cho mỗi nhánh (33.280 × 2)", "66.560", "0,07%"],
            ["Nút tổng hợp (Master Node)", "1 vector học được 64 chiều", "64", "< 0,01%"],
            ["Tầng chú ý dị thể (HS-GAL)", "Đồ thị dị thể 64 chiều (n_hs = 1)", "25.280", "0,03%"],
            ["Đầu phân loại tuyến tính", "Ma trận W [2, 320] + độ lệch b [2]", "642", "< 0,01%"],
            ["Tổng toàn mạng SSL-AASIST", "271 tensor tham số (+ 908 giá trị buffer BN)", "94.830.662", "100,00%"],
        ],
        col_widths_cm=[5.2, 5.8, 2.8, 2.2],
        right_cols={2, 3},
        source_note="Nguồn: Kiểm tra trực tiếp bằng model.named_parameters() trên out/v095_expanded/B_ce/best_model.pt (379.425.512 byte).",
    )

    add_heading(doc, 2, "2.4 Hàm mục tiêu, chiến lược huấn luyện và hiệu chuẩn suy luận")

    add_heading(doc, 3, "2.4.1 Hàm mất mát Dynamic Weighted Cross-Entropy và AM-Softmax")
    add_body(
        doc,
        "Tập huấn luyện thực tế của VieTrueVoice có sự mất cân bằng lớp đáng kể (47.000 dòng giọng thật so với 7.400 dòng giọng giả trong Train chính thức v1.0.0). Để tránh hiện tượng mô hình thiên lệch dự đoán lớp đa số mà không gây bù trừ kép (tuyệt đối không dùng đồng thời WeightedRandomSampler), trọng số lớp được tính động theo nghịch đảo tần suất thực tế của tập Train theo công thức (2.7):",
    )
    add_equation(
        doc,
        omml_sub(omml_r("w"), omml_r("c"))
        + omml_r(" = ", normal=True)
        + omml_frac(omml_r("N"), omml_r("2 · ", normal=True) + omml_sub(omml_r("N"), omml_r("c")))
        + omml_r(",     ", normal=True)
        + omml_sub(omml_acc(omml_r("w")), omml_r("c"))
        + omml_r(" = ", normal=True)
        + omml_r("clip", normal=True)
        + omml_delim(
            omml_frac(omml_sub(omml_r("w"), omml_r("c")), omml_sub(omml_r("w"), omml_r("0", normal=True)) + omml_r(" + ", normal=True) + omml_sub(omml_r("w"), omml_r("1", normal=True)))
            + omml_r(",  0,35,  0,65", normal=True)
        ),
        "2.7",
        "Trong đó N là tổng số mẫu huấn luyện, N<sub>c</sub> là số mẫu lớp c ∈ {0, 1}. Với nhánh B_zalo (7.400 giả và 47.000 thật), trọng số sau chuẩn hóa và kẹp biên là 0,65 cho lớp giả và 0,35 cho lớp thật nhằm triệt tiêu áp lực phạt cực đoan gây báo nhầm giọng thật.",
    )
    add_body(
        doc,
        "Trong giai đoạn tinh chỉnh nâng cao, hệ thống sử dụng hàm mất mát biên góc cộng tính AM-Softmax [20] kết hợp trọng số lớp theo công thức (2.8). Bằng cách chuẩn hóa L2 cả vector embedding và từng hàng ma trận trọng số phân loại, rồi trừ biên góc m = 0,20 vào cosine của lớp đúng trước khi nhân hệ số tỷ lệ s = 30,0, AM-Softmax ép cụm giọng thật co chặt hơn trên siêu cầu và mở rộng lề phân tách với giọng giả:",
    )
    add_equation(
        doc,
        omml_sub(omml_r("u"), omml_r("j"))
        + omml_r(" = ", normal=True)
        + omml_r("s")
        + omml_r(" · ", normal=True)
        + omml_delim(
            omml_r("cos ", normal=True)
            + omml_sub(omml_r("θ"), omml_r("j"))
            + omml_r(" − ", normal=True)
            + omml_r("m")
            + omml_r(" · ", normal=True)
            + omml_r("I", bold=True)
            + omml_delim(omml_r("j") + omml_r(" = ", normal=True) + omml_r("y"), beg="[", end="]")
        )
        + omml_r(",     ", normal=True)
        + omml_r("s")
        + omml_r(" = 30,0,  ", normal=True)
        + omml_r("m")
        + omml_r(" = 0,20", normal=True),
        "2.8",
        "Trong đó θ<sub>j</sub> là góc giữa vector đặc trưng chuẩn hóa L2 và vector trọng số lớp j; hàm chỉ báo I[j = y] bằng 1 khi j trùng nhãn đúng y và bằng 0 trong trường hợp còn lại.",
    )
    add_body(
        doc,
        "Quá trình huấn luyện tuân theo chiến lược hai pha nhằm chống quên thảm khốc (catastrophic forgetting) tri thức tiếng Việt của wav2vec 2.0 (Hình 2.3): Pha 1 (Warm-up) đóng băng toàn bộ 94,37 triệu tham số bộ mã hóa SSL và chỉ cập nhật 458.950 tham số của tầng chiếu và đồ thị AASIST với tốc độ học 10<sup>−4</sup>; Pha 2 (Joint Fine-tuning) mở khóa toàn mạng bằng bộ tối ưu AdamW (β<sub>1</sub> = 0,9, β<sub>2</sub> = 0,98, weight decay 10<sup>−4</sup>, kẹp chuẩn gradient 5,0) với tốc độ học phân tầng 10<sup>−6</sup> cho SSL và 10<sup>−5</sup> cho back-end. Ở phiên bản v1.0.0, sau hai lượt chạy đối chứng (Run 1: 54.225 dòng không có SPK_0001 đạt Dev EER 6,3203%; Run 2: 98.918 dòng bổ sung 175 dòng của giọng trầm SPK_0001 đạt Dev EER 5,9530%), bước hiệu chuẩn Pha 3 đóng băng encoder và tinh chỉnh đầu phân loại 1 epoch trên tập cân bằng 5.100 dòng lấy từ Train, sau đó nội suy tuyến tính trọng số theo công thức (2.9) tại α = 0,75 để chọn cấu hình hài hòa tốt nhất giữa bảo vệ giọng thật và chặn OmniVoice/VieNeu (Bảng 2.6).",
    )
    add_equation(
        doc,
        omml_sub(omml_r("W"), omml_r("phát hành", normal=True))
        + omml_r(" = ", normal=True)
        + omml_delim(omml_r("1 − ", normal=True) + omml_r("α"))
        + omml_r(" · ", normal=True)
        + omml_sub(omml_r("W"), omml_r("Run2,P2", normal=True))
        + omml_r(" + ", normal=True)
        + omml_r("α")
        + omml_r(" · ", normal=True)
        + omml_sub(omml_r("W"), omml_r("hiệu chỉnh", normal=True))
        + omml_r(",     ", normal=True)
        + omml_r("α")
        + omml_r(" = 0,75", normal=True),
        "2.9",
        "Trong đó W<sub>Run2,P2</sub> là trọng số sau Pha 2 của Run 2 và W<sub>hiệu chỉnh</sub> là trọng số sau 1 epoch hiệu chuẩn đầu phân loại; khi suy luận chỉ nạp duy nhất một checkpoint hợp nhất.",
    )
    add_figure(
        doc,
        ASSETS / "w09_img04.png",
        "Hình 2.3: Kiến trúc tổng thể SSL-AASIST, chiến lược huấn luyện 2 pha và nội suy đầu phân loại Dynamic Weighted CE (B_ce)",
        max_width_cm=15.4,
        max_height_cm=6.4,
    )
    add_table(
        doc,
        "Bảng 2.6: Đánh đổi hiệu năng khi quét hệ số nội suy α (gộp điểm asymmetric_veto, ngưỡng θ = 0)",
        ["Hệ số α", "SPK_0001 thật qua (%)", "5 SPK thật qua (%)", "EER Unseen VieNeu (%)", "Đảo lỗi OmniVoice (%)", "Dev BPCER (%)"],
        [
            ["0,65", "86,67% (13/15)", "92,86% (78/84)", "11,95%", "74,87% (146/195)", "7,50%"],
            ["0,75 (Chọn v1.0.0)", "93,33% (14/15)", "95,24% (80/84)", "11,29%", "72,82% (142/195)", "6,00%"],
            ["1,00 (Chỉ HeadOnly)", "100,00% (15/15)", "97,62% (82/84)", "13,09%", "63,08% (123/195)", "4,15%"],
        ],
        col_widths_cm=[3.2, 2.7, 2.7, 2.6, 2.8, 2.0],
        center_cols={0, 1, 2, 3, 4, 5},
        font_size=10.5,
        source_note="Nguồn: benchmarks/v8_pooling_ablation_report.json. Lưu ý minh bạch: nhóm 5 SPK xuất hiện trong bảng chọn α này nên mức độc lập hoàn toàn được thảo luận rõ ở Mục 4.3.",
    )

    add_heading(doc, 3, "2.4.2 Suy luận đa cửa sổ Consensus Asymmetric Veto và hiệu chuẩn độ tin cậy Platt")
    add_body(
        doc,
        "Khi vận hành thực tế, một tin nhắn thoại dài 4–15 giây thường có các khoảng ngập ngừng hoặc nhiễu cục bộ khiến việc chỉ cắt 4,0 giây đầu dễ bỏ sót dấu vết giả mạo ở nửa sau hoặc báo nhầm giọng thật. Do đó, hệ thống trích xuất tối đa K = 5 cửa sổ trượt độ dài 64.000 mẫu (4,0 giây) với bước nhảy 16.000 mẫu (1,0 giây; bật Dense Overlap Slicing dịch 0,5 giây cho các đoạn biên ≥ 50.000 mẫu để luôn có tối thiểu 2 cửa sổ), xếp chồng thành một mini-batch [K, 64.000] và chạy trong đúng một lượt forward pass song song.",
    )
    add_body(
        doc,
        "Để dung hòa giữa mục tiêu bảo vệ giọng thật (giảm BPCER) và ngăn chặn đoạn giả lọt lưới nhờ một cửa sổ vô thanh vọt dương (giảm APCER), bản phát hành v1.0.0 sử dụng cơ chế tổng hợp điểm Consensus Asymmetric Veto (Bảng 2.7 và Hình 2.4). Quyết định cuối dùng ngưỡng vận hành θ = 0,0: nếu S ≥ 0 gắn nhãn BONA_FIDE, nếu S < 0 gắn nhãn SPOOF; riêng vùng giáp ranh |S − θ| ≤ 8,0 tự động bật cờ BORDERLINE yêu cầu kiểm tra thận trọng qua kênh phụ.",
    )
    add_table(
        doc,
        "Bảng 2.7: Quy tắc tổng hợp điểm đa cửa sổ Consensus Asymmetric Veto (mode='asymmetric_veto')",
        ["Điều kiện quan sát trên vector điểm cửa sổ s = [s<sub>1</sub>, …, s<sub>K</sub>]", "Công thức điểm gộp S và ý nghĩa kỹ thuật"],
        [
            ["Mọi cửa sổ đều thỏa s<sub>i</sub> ≥ −12,0", "S = max(s<sub>i</sub>): Không có bằng chứng giả mạo mạnh; giữ cực đại để bảo vệ giọng thật."],
            ["Tồn tại s<sub>i</sub> < −12,0 và K ∈ {1, 2}", "S = mean(s<sub>i</sub>): Lấy trung bình để cân bằng bằng chứng trên đoạn thoại ngắn."],
            ["Tồn tại s<sub>i</sub> < −12,0, K ≥ 3 và điểm lớn thứ hai s<sub>(K−1)</sub> ≥ +6,0", "S = s<sub>(K−1)</sub>: Có sự đồng thuận từ ít nhất hai cửa sổ giọng thật, cứu hộ câu thật bị nhiễu cục bộ."],
            ["Các trường hợp còn lại khi tồn tại s<sub>i</sub> < −12,0", "S = mean(s \\ {max(s)}): Bỏ đỉnh dương đơn lẻ (trimmed-mean) để chặn câu giả lọt lưới."],
        ],
        col_widths_cm=[6.5, 9.5],
    )
    add_figure(
        doc,
        ASSETS / "w09_img05.png",
        "Hình 2.4: Minh họa cơ chế Consensus Asymmetric Veto cứu hộ đoạn giọng thật có nhiễu đầu câu (A) và chặn đoạn giọng giả lọt đỉnh cục bộ (B)",
        max_width_cm=15.4,
        max_height_cm=6.2,
    )
    add_body(
        doc,
        "Khắc phục hiện tượng bão hòa xác suất giả mạo 99,9% của hàm sigmoid thô khi biên độ điểm AM-Softmax trải rộng trong [−50; +50], tầng quyết định (src/app/decision.py) áp dụng hiệu chuẩn nhiệt độ Platt Scaling theo công thức (2.10) với T<sub>calib</sub> = 6,0 (khớp sát nhiệt độ tối ưu Balanced-NLL T<sup>*</sup> = 5,45 ước lượng riêng trên 11.401 mẫu Dev, không rò rỉ Test hay 5 tình nguyện viên), kèm cơ chế chiết khấu độ tin cậy khi độ lệch chuẩn giữa các cửa sổ vượt quá 6,0 và kẹp an toàn trong [0,1%; 99,9%] theo chuẩn NIST (Hình 2.5):",
    )
    add_equation(
        doc,
        omml_r("P")
        + omml_delim(omml_r("bonafide", normal=True) + omml_r(" | ", normal=True) + omml_r("S"))
        + omml_r(" = ", normal=True)
        + omml_frac(
            omml_r("1", normal=True),
            omml_r("1 + ", normal=True)
            + omml_r("exp", normal=True)
            + omml_delim(
                omml_r("−", normal=True)
                + omml_frac(
                    omml_r("S") + omml_r(" − ", normal=True) + omml_r("θ"),
                    omml_sub(omml_r("T"), omml_r("calib", normal=True)),
                )
            ),
        )
        + omml_r(",     ", normal=True)
        + omml_sub(omml_r("T"), omml_r("calib", normal=True))
        + omml_r(" = 6,0", normal=True),
        "2.10",
        "Trong đó S là điểm gộp từ Consensus Asymmetric Veto, θ = 0,0 là ngưỡng quyết định và T<sub>calib</sub> = 6,0 là tham số nhiệt độ hiệu chuẩn.",
    )
    add_figure(
        doc,
        ASSETS / "w09_img06.png",
        "Hình 2.5: Đường cong hiệu chuẩn Platt Temperature Scaling (T = 6,0) và vùng biên thận trọng BORDERLINE [−8; +8]",
        max_width_cm=14.6,
        max_height_cm=6.0,
    )

    add_heading(doc, 2, "2.5 Phương pháp đánh giá khoa học và nền tảng triển khai")

    add_heading(doc, 3, "2.5.1 Các độ đo sinh trắc học và kiểm định thống kê")
    add_body(
        doc,
        "Do tập kiểm thử thực tế mất cân bằng lớp lớn (tập P2 có 13.735 mẫu thật so với 2.245 mẫu giả Seen), độ chính xác tổng thể Accuracy dễ gây ngộ nhận vì một mô hình luôn đoán giọng thật vẫn đạt trên 85%. Đồ án sử dụng hệ thống độ đo chuẩn của cộng đồng ASVspoof và NIST SRE [11]: tỷ lệ bỏ sót giả mạo APCER (tương ứng FNR khi chọn SPOOF làm lớp dương), tỷ lệ báo nhầm giọng thật BPCER (tương ứng FPR), tỷ lệ lỗi cân bằng EER (2.11), hàm chi phí phát hiện cực tiểu chuẩn hóa minDCF (2.12) và chỉ số F1 lớp giả (2.13):",
    )
    add_equation(
        doc,
        omml_r("EER", normal=True)
        + omml_r(" = ", normal=True)
        + omml_r("APCER", normal=True)
        + omml_delim(omml_sup(omml_r("θ"), omml_r("*", normal=True)))
        + omml_r(" = ", normal=True)
        + omml_r("BPCER", normal=True)
        + omml_delim(omml_sup(omml_r("θ"), omml_r("*", normal=True))),
        "2.11",
        "Trong đó θ<sup>*</sup> là ngưỡng quyết định tại giao điểm đường cong sai số bỏ sót và sai số báo nhầm, được nội suy chính xác từ đường DET.",
    )
    add_equation(
        doc,
        omml_r("minDCF", normal=True)
        + omml_r(" = ", normal=True)
        + omml_lim_low(omml_r("min", normal=True), omml_r("t"))
        + omml_frac(
            omml_sub(omml_r("C"), omml_r("miss", normal=True))
            + omml_delim(omml_r("1 − ", normal=True) + omml_sub(omml_r("P"), omml_r("spoof", normal=True)))
            + omml_r(" · BPCER", normal=True)
            + omml_delim(omml_r("t"))
            + omml_r(" + ", normal=True)
            + omml_sub(omml_r("C"), omml_r("fa", normal=True))
            + omml_r(" · ", normal=True)
            + omml_sub(omml_r("P"), omml_r("spoof", normal=True))
            + omml_r(" · APCER", normal=True)
            + omml_delim(omml_r("t")),
            omml_r("min", normal=True)
            + omml_delim(
                omml_sub(omml_r("C"), omml_r("miss", normal=True))
                + omml_delim(omml_r("1 − ", normal=True) + omml_sub(omml_r("P"), omml_r("spoof", normal=True)))
                + omml_r(",  ", normal=True)
                + omml_sub(omml_r("C"), omml_r("fa", normal=True))
                + omml_r(" · ", normal=True)
                + omml_sub(omml_r("P"), omml_r("spoof", normal=True))
            ),
        ),
        "2.12",
        "Trong mã nguồn đánh giá của đồ án, bộ tham số chuẩn sử dụng P<sub>spoof</sub> = 0,05 và C<sub>miss</sub> = C<sub>fa</sub> = 1 (tương đương 0,95·BPCER + 0,05·APCER chia chuẩn hóa cho 0,05).",
    )
    add_equation(
        doc,
        omml_sub(omml_r("F1", normal=True), omml_r("spoof", normal=True))
        + omml_r(" = ", normal=True)
        + omml_frac(
            omml_r("2 · TP", normal=True),
            omml_r("2 · TP + FP + FN", normal=True),
        ),
        "2.13",
        "Trong đó TP là số mẫu giả bị chặn đúng (S < 0), FN là số mẫu giả bị bỏ sót và FP là số mẫu thật bị báo nhầm thành giả.",
    )
    add_body(
        doc,
        "Mọi ước lượng EER và F1 trên tập có nhiều người nói đều đi kèm khoảng tin cậy 95% tính bằng phương pháp Speaker-Cluster Bootstrap (1.000 lượt lấy mẫu lại có hoàn lại theo từng cụm người nói, cố định seed 42). Việc tái lấy mẫu theo cụm người nói thay vì theo từng tệp giúp bảo toàn tương quan nội bộ giữa các biến thể nén codec của cùng một người nói, tránh ước lượng khoảng tin cậy hẹp giả tạo.",
    )

    add_heading(doc, 3, "2.5.2 Ngăn xếp công nghệ, bảo mật sinh trắc học và kiến thức AWS Academy")
    add_body(
        doc,
        "Hệ thống VieTrueVoice được cài đặt trên nền tảng Python 3.12, PyTorch 2.6 (CUDA cho huấn luyện và CPU tối ưu cho triển khai), torchaudio, librosa, soundfile, Hugging Face Transformers, FFmpeg, FastAPI, giao diện Web thuần HTML/CSS/Canvas/WebGL, python-telegram-bot, pytest và Docker Compose. Toàn bộ kiến thức từ ba khóa học AWS Academy thuộc Gói A (đã hoàn thành 100%) được ánh xạ trực tiếp vào thiết kế kiến trúc, bảo mật và dự toán chi phí tại Bảng 2.8.",
    )
    add_table(
        doc,
        "Bảng 2.8: Ánh xạ tri thức từ ba khóa học AWS Academy (Gói A) vào kiến trúc VieTrueVoice",
        ["Khóa học AWS Academy", "Tiến độ & Chứng nhận (Credly)", "Áp dụng cụ thể trong đồ án"],
        [
            ["AWS Academy Cloud Foundations (20 giờ)", "Hoàn thành 100% (19/10/2026)\ncredly.com/go/2rUjBbsu", "Áp dụng mô hình Trách nhiệm chia sẻ (Shared Responsibility) và tối ưu chi phí hạ tầng."],
            ["AWS Academy Cloud Security Foundations (20 giờ)", "Hoàn thành 100% (27/10/2026)\ncredly.com/go/izYqMjPx", "Thiết kế bảo mật hai lớp: xử lý RAM Zero-Persistence + S3 Lifecycle 24h; Magic Bytes + Non-root container + IAM Least Privilege + HMAC-SHA256."],
            ["AWS Academy Cloud Architecting (60 giờ)", "Hoàn thành 100% (30/10/2026)\ncredly.com/go/DFbUaMPl", "Đóng gói container microservices, cân bằng CPU/GPU Spot Instance và lập bảng dự toán chi phí AWS cho 3 quy mô người dùng."],
        ],
        col_widths_cm=[4.4, 4.2, 7.4],
    )


# ---------------------------------------------------------------------------
# CHƯƠNG 3. KẾT QUẢ THỰC NGHIỆM
# ---------------------------------------------------------------------------
def build_chapter_3(doc: docx.Document) -> None:
    add_heading(doc, 1, "CHƯƠNG 3. KẾT QUẢ THỰC NGHIỆM")

    add_heading(doc, 2, "3.1 Thiết kế kiến trúc hệ thống và cài đặt ứng dụng")

    add_heading(doc, 3, "3.1.1 Kiến trúc Container C4 Mức 2 và ba quyết định thiết kế (ADR)")
    add_body(
        doc,
        "Hệ thống VieTrueVoice được tổ chức theo kiến trúc phân tách rõ ba lớp: tầng tiếp nhận đa kênh (WebGL Forensics UI tại / và Bot Telegram), tầng dịch vụ suy luận in-memory (FastAPI server nạp duy nhất một checkpoint v1.0.0 qua hàm resolve_default_checkpoint()) và tầng lưu vết kiểm toán ẩn danh SHA-256 (Hình 3.1). Thiết kế hệ thống được neo chặt bởi ba Hồ sơ Quyết định Kiến trúc (ADR):",
    )
    add_bullet(doc, "ADR-001 (Biểu diễn SSL-AASIST và nội suy Dynamic Weighted CE (B_ce)): ", "Lựa chọn wav2vec 2.0 tiếng Việt ghép Compact AASIST thay cho LFCC+GMM để bảo toàn góc pha, đồng thời áp dụng nội suy đầu phân loại α = 0,75 nhằm giữ cân bằng giữa bảo vệ giọng thật trầm và phát hiện CFM/AR Codec.")
    add_bullet(doc, "ADR-002 (Đa kênh nén Zalo/PSTN/GSM kết hợp Consensus Asymmetric Veto): ", "Đưa đủ năm biến thể kênh nén và RawBoost vào huấn luyện, kết hợp gộp điểm đa cửa sổ có kiểm tra đồng thuận để chống lệch miền nén kênh mà không làm bùng nổ báo nhầm.")
    add_bullet(doc, "ADR-003 (Xử lý RAM Zero-Persistence, khóa công khai an toàn và hiệu chuẩn T = 6,0): ", "Giải mã luồng byte trực tiếp qua io.BytesIO và FFmpeg pipe, chỉ ghi log SHA-256 tuân thủ Luật 91/2025/QH15 [14]; tách biệt cấu hình triển khai công khai gọn nhẹ trên CPU bằng cách khóa mặc định tính năng nhân bản trực tiếp (VTV_ENABLE_LIVE_CLONE=false).")
    add_figure(
        doc,
        ASSETS / "full_img05.png",
        "Hình 3.1: Sơ đồ kiến trúc Container C4 Mức 2 của hệ thống VieTrueVoice phiên bản v1.0.0",
        max_width_cm=15.4,
        max_height_cm=6.8,
    )

    add_heading(doc, 3, "3.1.2 Xây dựng kho dữ liệu đối xứng Voice_Final và hệ thống manifest")
    add_body(
        doc,
        "Quy trình tổng hợp và tổ chức dữ liệu được tự động hóa toàn diện từ khâu tuyển chọn clip tham chiếu 3,5–7,5 giây, sinh mẫu giả đối xứng 1:1 giữa nhánh V7 (VieNeu-TTS) và nhánh V8 (OmniVoice CFM) đạt đúng 6.445 tệp WAV (4.795 VIVOS từ 65 người nói, 1.225 Common Voice từ 25 người nói và 425 tệp thuộc nhóm tình nguyện viên), lọc bốn cổng chất lượng và nhân bản qua năm kênh nén (Hình 3.2). Toàn bộ kho lưu trữ nghiệm thu Voice_Final đạt quy mô 103.189 tệp âm thanh (70.174 bản thật, 13.955 bản giả nhánh V7 và 19.060 bản giả nhánh V8), đi kèm chỉ mục đối chiếu SHA-256 (VOICE_FINAL_MANIFEST.csv). Bảng 3.1 thống kê chi tiết sáu tệp manifest chính thức phục vụ huấn luyện, hiệu chuẩn và đánh giá của phiên bản v1.0.0.",
    )
    add_figure(
        doc,
        ASSETS / "w09_img08.png",
        "Hình 3.2: Luồng xây dựng kho dữ liệu đối xứng 103.189 tệp, lọc bốn cổng và phân hoạch chống rò rỉ",
        max_width_cm=15.4,
        max_height_cm=6.4,
    )
    add_table(
        doc,
        "Bảng 3.1: Thống kê quy mô và phân bố lớp trên sáu manifest chuẩn của phiên bản v1.0.0",
        ["Tệp manifest / Tập dữ liệu", "Số người nói", "Mẫu thật", "Mẫu giả", "Tổng dòng", "Vai trò trong quy trình"],
        [
            ["train_v8_f5_omni_no_spk1.csv (Run 1)", "99", "46.925", "7.300", "54.225", "Huấn luyện đối chứng không có SPK_0001"],
            ["train_v8_f5_omni_with_spk1.csv (Run 2)", "100", "47.000", "7.400", "98.918", "Huấn luyện chính thức (3.710 F5 + 3.690 Omni)"],
            ["dev_v8_f5_omni.csv", "15", "10.490", "1.915", "11.401", "Chọn checkpoint & hiệu chuẩn nhiệt độ T = 6,0"],
            ["test_indomain_v8_f5_omni.csv (P2 Seen)", "15", "13.735", "2.245", "15.980", "Đánh giá ngang hàng (1.125 F5 + 1.120 Omni)"],
            ["train_v8_balanced_ft.csv (Pha 3)", "99", "2.450", "2.650", "5.100", "Hiệu chuẩn đầu phân loại 1 epoch (trích từ Train)"],
            ["unseen_vieneu_benchmark.csv (P3)", "15", "0", "955", "955", "Phần giả Unseen VieNeu-TTS trên nhóm Dev"],
        ],
        col_widths_cm=[5.2, 1.8, 1.9, 1.8, 2.0, 3.3],
        right_cols={1, 2, 3, 4},
        font_size=10.5,
    )

    add_heading(doc, 3, "3.1.3 Giao diện WebGL Forensics UI, Telegram Bot, tối ưu VPS 24/7 và bảo mật")
    add_body(
        doc,
        "Giao diện người dùng được nâng cấp từ Gradio sang ứng dụng Web độc lập phục vụ trực tiếp tại đường dẫn gốc / của FastAPI (src/app/static/index.html, js/app.js, js/charts.js, js/audio-recorder.js). Người dùng chỉ cần tối đa ba thao tác (chọn tệp âm thanh hoặc ghi âm trực tiếp qua micro trình duyệt đã tắt bộ lọc khử ồn WebRTC → nhấn thẩm định → đọc kết luận BONA_FIDE / SPOOF / BORDERLINE). Phía máy chủ, module src/app/forensics.py trích xuất trực tiếp trên RAM bốn biểu đồ phân tích âm học hiển thị trên Canvas HD gồm phổ Mel-Spectrogram 48 băng kèm vạch giới hạn băng thông 3,4 kHz và 4,0 kHz, dạng sóng thời gian, biểu đồ điểm từng cửa sổ Consensus Asymmetric Veto và đường cong hiệu chuẩn Platt T = 6,0 (Hình 3.3 và Hình 3.4). Trên môi trường phát triển cục bộ có GPU, Tab 02 cho phép ghi âm hoặc nạp mẫu chuẩn và nhân bản trực tiếp qua OmniVoice CFM để đối soát song song Bản gốc và Bản nhân bản (Hình 3.5); ở chế độ triển khai công khai mặc định (VTV_ENABLE_LIVE_CLONE=false), Tab 02 bị ẩn và endpoint /api/v1/clone-and-audit trả HTTP 403 cùng trang lỗi 404.html.",
    )
    add_figure(
        doc,
        ASSETS / "full_img21.png",
        "Hình 3.3: Giao diện WebGL Forensics (/) kiểm thử thực tế trên trình duyệt Microsoft Edge (11/12/2026) — mẫu giọng thật trả nhãn BONA_FIDE (S = +17,111)",
        max_width_cm=14.6,
        max_height_cm=7.8,
    )
    add_figure(
        doc,
        ASSETS / "full_img22.png",
        "Hình 3.4: Giao diện WebGL Forensics (/) kiểm thử thực tế trên Microsoft Edge (11/12/2026) — mẫu giả nén Zalo Opus 24 kbps trả nhãn SPOOF (S = −10,735)",
        max_width_cm=14.6,
        max_height_cm=7.8,
    )
    add_figure(
        doc,
        ASSETS / "full_img07.png",
        "Hình 3.5: Chế độ đối chứng nội bộ (Tab 02) so sánh trực tiếp Bản Gốc (+17,11) và Bản Nhân Bản Zero-Shot OmniVoice CFM (−15,88)",
        max_width_cm=14.2,
        max_height_cm=7.6,
    )
    add_body(
        doc,
        "Song song với giao diện Web, Bot Telegram (src/app/bot.py) tiếp nhận tin nhắn thoại chuyển tiếp hoặc ghi âm trực tiếp, giải mã in-memory qua BytesIO và phản hồi tức thì trong hộp chat. Khắc phục hiện tượng cổng khử nhiễu phần cứng (OS Noise-Gate) trên điện thoại iOS/Android cắt phẳng nền âm học gây báo nhầm giọng thật, Bot bổ sung micro comfort dither 0,0012 (−58 dBFS) riêng cho nhánh message.voice (giữ nguyên waveform gốc cho tệp tải lên message.audio và API /api/v1/predict), giúp tỷ lệ nhận đúng giọng thật mô phỏng mic điện thoại tăng từ 46,7% lên 100,0% trên SPK_0001 và từ 83,3% lên 95,8% trên năm tình nguyện viên trong khi vẫn chặn 100% cả ba bộ sinh TTS.",
    )
    add_figure(
        doc,
        ASSETS / "v1_telegram_demo.png",
        "Hình 3.5b: Minh họa thực tế Bot Telegram (@vitruevoice_tai_bot) chạy v1.0.0 (B_ce, ngưỡng −11,5357) phân loại trực tiếp mẫu thật VIVOS (+15,8966) và mẫu giả Zalo Opus (−13,8870)",
        max_width_cm=11.5,
        max_height_cm=6.4,
    )
    add_body(
        doc,
        "Để tối ưu triển khai 24/7 trên máy chủ VPS CPU dung lượng RAM hạn chế (commit f2811dc), đồ án đóng gói Dockerfile.deploy, docker-compose.deploy.yml và trình khởi chạy hợp nhất scripts/run_vps.py cho phép FastAPI Web UI và Telegram Bot chia sẻ duy nhất một phiên bản mô hình trong một tiến trình. Tệp cấu hình src/models/wav2vec2_vn_config.json (2,17 KB) kết hợp khởi tạo trên thiết bị meta (torch.device('meta') và assign=True) giúp loại bỏ hoàn toàn bước tải 1,44 GB từ Hugging Face Hub và giảm phân nửa lượng RAM đỉnh lúc nạp. Về bảo mật DevSecOps (Hình 3.6), hệ thống thực thi đồng thời hai lớp phòng vệ: (1) Zero-Persistence RAM và ẩn danh SHA-256 (0 byte âm thanh lưu đĩa qua 299 lượt chạy); và (2) kiểm tra Magic Bytes chặn tệp giả đuôi trả HTTP 400, vận hành container dưới quyền không đặc quyền appuser và xác thực webhook Zalo bằng chữ ký HMAC-SHA256 dùng hàm so sánh hằng số thời gian hmac.compare_digest.",
    )
    add_figure(
        doc,
        ASSETS / "w09_img11.png",
        "Hình 3.6: Kiến trúc đóng gói Docker Compose và luồng xử lý âm thanh trên RAM không lưu vết đĩa",
        max_width_cm=15.4,
        max_height_cm=6.2,
    )

    add_heading(doc, 2, "3.2 Kiểm thử phần mềm tự động, bộ AI Eval và yêu cầu phi chức năng")

    add_heading(doc, 3, "3.2.1 Kiểm thử đơn vị TDD trên CI và bộ đánh giá AI Eval 30 tình huống")
    add_body(
        doc,
        "Toàn bộ các khối chức năng trọng yếu gồm tiền xử lý âm thanh, nối lặp Repeat Padding, bộ nạp Magic Bytes, phân hoạch chống rò rỉ, hàm mất mát Dynamic Weighted CE / AM-Softmax, gộp điểm đa cửa sổ Consensus Asymmetric Veto, hiệu chuẩn nhiệt độ T = 6,0, trích xuất phổ forensics, REST API, Bot Telegram và tối ưu nạp ngoại tuyến VPS đều được bảo vệ bằng bộ kiểm thử tự động pytest theo quy trình TDD. Trên GitHub Actions CI mốc v1.0.0 (Run 47611120962, commit f2811dc), bộ kiểm thử đạt 401 bài vượt qua (3 bài bỏ qua hợp lệ trên Ubuntu runner do không gắn kho audio cục bộ); tới đợt hoàn thiện v1.0 (tag v1.0.0), toàn bộ bộ kiểm thử cục bộ mở rộng đạt 416/416 bài xanh (0 lỗi, 67,35 giây; GitHub Actions CI Success). Danh sách 12 ca kiểm thử đại diện được trình bày tại Phụ lục 2.",
    )
    add_body(
        doc,
        "Bên cạnh kiểm thử phần mềm, bộ đánh giá tình huống AI Eval gồm 30 ca thực tế (10 ca giọng thật khó, 10 ca giả mạo Seen TTS và 10 ca lấy từ lỗi thật từng gặp trong quá trình phát triển) kết hợp đọc kiểm chứng thủ công 10 bản ghi đạt 29/30 ca chính xác (96,67%). Hai nhóm lỗi nghiêm trọng đã được chẩn đoán và xử lý dứt điểm là lỗi bỏ sót mẫu giả hạ cao độ −6 semitones (khắc phục bằng tăng cường pitch-shift hai chiều và AM-Softmax) và lỗi báo nhầm giọng thật trên micro trình duyệt/điện thoại (khắc phục bằng tắt WebRTC ANS và micro-dither Bot). Ca duy nhất chưa vượt ngưỡng (EV-10) là giọng Kokoro hạ pitch −6 semitones trộn nhiễu mưa băng rộng mạnh đạt điểm +2,14, được ghi nhận trung thực trong phần phân tích giới hạn.",
    )

    add_heading(doc, 3, "3.2.2 Đánh giá tổng hợp các yêu cầu phi chức năng (NFR)")
    add_body(
        doc,
        "Bảng 3.2 tổng hợp kết quả đo kiểm bốn yêu cầu phi chức năng cốt lõi của hệ thống. Hạng mục khảo sát trải nghiệm Pilot với đơn vị bên ngoài đã được loại khỏi phạm vi thực hiện theo quyết định chốt đồ án, nên tính dễ sử dụng được xác minh trực tiếp bằng luồng thao tác trên giao diện Web (đạt tối đa 3 thao tác) và kiểm thử đầu cuối thực tế.",
    )
    add_table(
        doc,
        "Bảng 3.2: Tổng hợp kết quả kiểm chứng các yêu cầu phi chức năng (NFR)",
        ["Mã NFR", "Mục tiêu định lượng", "Bằng chứng đo đạc thực tế", "Kết quả"],
        [
            ["NFR-1: Độ trễ", "Trung vị P50 ≤ 3,0 giây", "30 lượt chuẩn API: 1,101s; 299 lượt nhật ký cục bộ: P50 = 0,5717s (P90 = 1,8623s); GPU RTX 3050: 41,4 ms.", "ĐẠT"],
            ["NFR-2: Độ chính xác", "In-domain ≤ 8%; Unseen ≤ 15%", "Test Seen P2 (24.840 tệp): EER 5,32%; Unseen VieNeu P2: 11,82%–11,29%; P4: 6,90%.", "ĐẠT"],
            ["NFR-3: Bảo mật sinh trắc", "100% log SHA-256; 0 byte lưu đĩa", "Kiểm toán 299 bản ghi latency_log.json, giải mã RAM BytesIO, Magic Bytes HTTP 400, container non-root.", "ĐẠT"],
            ["NFR-4: Khả năng vận hành", "Chạy 1 lệnh Docker; tối ưu chi phí", "Docker Compose 0 VNĐ cục bộ; gói run_vps.py nạp 1 model offline; dự toán AWS ~21 VNĐ/lượt ở mức 1.000 user/ngày.", "ĐẠT"],
        ],
        col_widths_cm=[3.2, 3.6, 7.6, 1.6],
        center_cols={3},
    )

    add_heading(doc, 2, "3.3 Kết quả thực nghiệm đối chứng mô hình (P1–P4) và phân tích sâu")

    add_heading(doc, 3, "3.3.1 Giao thức đánh giá và kết quả đối chứng nén kênh (P1 – CH1/H1)")
    add_body(
        doc,
        "Để tách bạch rõ tác động của tăng cường nén kênh với năng lực tổng quát hóa sang công cụ TTS mới, đồ án thiết kế bốn giao thức đánh giá công bằng P1–P4 (Bảng 3.3). Giao thức P1 tái lập phép đối chứng có kiểm soát ở Tuần 5 trên cùng 9.399 dòng eval thuộc 15 người nói VIVOS giữa ba nhánh mô hình SSL-AASIST cùng kiến trúc: Nhánh A (chỉ học âm thanh sạch), Nhánh B0 (chỉ bổ sung nén codec) và Nhánh B (nén codec kết hợp RawBoost trực tuyến). Kết quả tại Bảng 3.4 và Hình 3.7A khẳng định giả thuyết H1: bổ sung nén kênh và RawBoost làm giảm tương đối 40,46% EER trên kênh AMR-NB (từ 28,06% xuống 16,70%) và 47,55% EER trên kênh G.711 A-law (từ 28,13% xuống 14,75%) với khoảng tin cậy 95% hoàn toàn không chồng lấn; riêng kỹ thuật RawBoost đóng góp độc lập thêm 13,79% đến 22,06% mức giảm EER tương đối so với Nhánh B0.",
    )
    add_table(
        doc,
        "Bảng 3.3: Phạm vi dữ liệu và mục tiêu của bốn giao thức đánh giá P1–P4",
        ["Giao thức", "Phạm vi dữ liệu và quy ước đối chứng"],
        [
            ["P1 · Tác động nén kênh", "9.399 dòng eval của 15 người nói VIVOS (W05). Đối chứng nhánh A (sạch) → B0 (codec) → B (codec + RawBoost) trên AMR-NB và G.711 A-law."],
            ["P2 · Kiểm thử ngang hàng", "15 người nói VIVOS tách biệt khỏi Train/Dev. Dùng chung 13.735 tệp thật để đấu với 2.245 tệp giả Seen (F5 + OmniVoice) và 1.120 tệp giả Unseen (VieNeu-TTS)."],
            ["P3 · Chuyển miền Dev", "15 người nói Dev hỗn hợp (10 VIVOS + 5 Common Voice). Ghép 2.000 mẫu thật chọn phân tầng với 955 mẫu giả Unseen VieNeu-TTS."],
            ["P4 · Nhóm tình nguyện", "5 tình nguyện viên độc lập (SPK_0003..0007) cô lập khỏi Train/Dev. Gồm 420 mẫu thật (84 × 5 codec) và 1.125 mẫu giả (375 mỗi bộ sinh F5, OmniVoice, VieNeu), tổng 1.545 tệp."],
        ],
        col_widths_cm=[3.8, 12.2],
    )
    add_table(
        doc,
        "Bảng 3.4: Kết quả đối chứng nén kênh thoại (Giao thức P1 — Giả thuyết H1)",
        ["Kênh thoại băng hẹp", "Nhánh A (Sạch)", "Nhánh B0 (Codec)", "Nhánh B (Codec + RawBoost)", "Giảm B so A", "Giảm B so B0"],
        [
            ["AMR-NB (8 kHz, 12,2 kbps)", "28,06% [24,48–32,30%]", "19,38%", "16,70% [12,67–20,81%]", "−40,46% (ĐẠT)", "−13,79%"],
            ["G.711 A-law (8 kHz, 64 kbps)", "28,13% [23,00–33,45%]", "18,93%", "14,75% [10,52–19,38%]", "−47,55% (ĐẠT)", "−22,06%"],
        ],
        col_widths_cm=[3.8, 3.2, 2.0, 3.2, 2.0, 1.8],
        center_cols={1, 2, 3, 4, 5},
        font_size=10.5,
    )
    add_figure(
        doc,
        ASSETS / "w09_img12.png",
        "Hình 3.7: (A) Đối chứng CH1 giữa các nhánh A, B0 và B trên giao thức P1; (B) Độ bền EER của bản phát hành v1.0.0 qua cả năm kênh truyền trên P2",
        max_width_cm=15.4,
        max_height_cm=6.4,
    )

    add_heading(doc, 3, "3.3.2 Kết quả kiểm thử In-domain (P2), chuyển miền (P3) và 5 tình nguyện viên (P4)")
    add_body(
        doc,
        "Trên bản phát hành chính thức v1.0.0 (Dynamic Weighted CE (B_ce), gộp điểm asymmetric_veto, ngưỡng vận hành θ = −11,5357 khóa trên dev_v095 (S < θ cho lớp giả)), kết quả chấm lại từ chính các tệp âm thanh vật lý trong Voice_Final (18.645 tệp có điểm, đối chiếu SHA-256) và giao thức P1–P4 được tổng hợp tại Bảng 3.5. Ghi chú minh bạch: lần chấm lại ngày 11/12/2026 trên cùng 13.735 tệp thật P2 xuất hiện sai khác rất nhỏ 2 FP so với bản JSON lịch sử W09 (làm F1 Seen dịch từ 80,49% sang 80,46% và EER dịch từ 5,61% sang 5,32%–5,32% do cách lọc dòng ref/enroll và nội suy DET).",
    )
    add_table(
        doc,
        "Bảng 3.5: Tổng hợp kết quả đánh giá của checkpoint phát hành v1.0.0 trên P2, P3 và P4",
        ["Giao thức / Bộ sinh", "Số tệp", "EER (%) [KTC 95%]", "ROC-AUC", "minDCF", "FNR / APCER", "FPR / BPCER", "F1 giả"],
        [
            ["P2 · Seen gộp (F5+Omni)", "15.980", "5,32% [3,00–8,62%]", "0,9801", "0,3844", "4,99%", "6,73%", "80,46%"],
            ["  ↳ P2 · F5-TTS (Seen)", "14.860", "2,81% [1,16–4,96%]", "0,9901", "0,3062", "1,51%", "6,73%", "70,19%"],
            ["  ↳ P2 · OmniVoice (Seen)", "14.855", "7,95% [4,21–12,18%]", "0,9701", "0,4407", "8,48%", "6,73%", "66,80%"],
            ["P2 · VieNeu (Unseen H2)", "14.855", "11,29% [7,07–17,14%]", "0,9481", "0,6317", "21,16%", "6,73%", "60,33%"],
            ["P3 · Dev VieNeu (Unseen)", "2.955", "12,00% [8,20–17,09%]", "0,9341", "0,8933", "20,42%", "6,05%", "82,79%"],
            ["P4 · 5 SPK gộp (3 TTS)", "1.545", "7,38% [4,71–10,13%]", "0,9799", "—", "8,00%", "5,24%", "94,87%"],
            ["  ↳ P4 · F5-TTS", "795", "2,67% [0,00–4,80%]", "0,9984", "0,1227", "0,00%", "5,24%", "97,15%"],
            ["  ↳ P4 · OmniVoice", "795", "11,82% [5,87–15,80%]", "0,9551", "0,5304", "16,53%", "5,24%", "88,17%"],
            ["  ↳ P4 · VieNeu (Unseen)", "795", "6,90% [2,00–11,20%]", "0,9861", "0,3519", "7,47%", "5,24%", "93,28%"],
        ],
        col_widths_cm=[3.8, 1.4, 3.0, 1.4, 1.4, 1.7, 1.7, 1.6],
        right_cols={1, 3, 4, 5, 6, 7},
        center_cols={2},
        font_size=9.5,
        source_note="Nguồn: out/bao_cao_tong_hop/results/metrics/evaluation_metrics.json (chấm lại 11/12/2026) và benchmarks/v094_fair_benchmark_protocol.json (P3).",
    )
    add_body(
        doc,
        "Bảng 3.6 phân rã EER và tỷ lệ lỗi theo từng kênh truyền trên tập P2. Trên nhóm Seen, EER duy trì ổn định trong khoảng 4,88% (AMR-NB) đến 6,11% (G.711 A-law), thấp hơn ngưỡng mục tiêu 8,0% trên cả 5/5 điều kiện kênh. Với bộ sinh chưa gặp VieNeu-TTS, EER nằm trong khoảng 11,01% (WAV 16 kHz) đến 13,09% (Zalo AAC 76 kbps), đạt mục tiêu ≤ 15,0% theo ước lượng điểm trên mọi kênh, dù FNR tại ngưỡng cố định S = 0 lên tới 25,00% trên G.711 A-law và 22,32% trên Zalo Opus 24 kbps. Khi kiểm tra độ hiệu chuẩn xác suất lớp giả sigmoid(−S/6) theo 10 khoảng đều (trước bước phạt phương sai cửa sổ), Brier score đạt 0,0531 (P2 Seen) và 0,0615 (P2 VieNeu), còn sai số hiệu chuẩn ECE lần lượt là 10,17% và 10,76%.",
    )
    add_table(
        doc,
        "Bảng 3.6: Hiệu năng phân rã theo năm kênh truyền trên tập kiểm thử P2 (ngưỡng S = 0)",
        ["Kênh thoại", "P2 Seen EER", "P2 Seen F1", "P2 Seen FPR/FNR", "P2 VieNeu EER", "P2 VieNeu F1", "P2 VieNeu FNR"],
        [
            ["WAV 16 kHz (Clean)", "5,52%", "80,04%", "6,96% / 4,45%", "11,01%", "59,97%", "20,09%"],
            ["Zalo AAC 76 kbps", "5,79%", "75,84%", "9,14% / 4,23%", "13,09%", "55,07%", "18,75%"],
            ["Zalo Opus 24 kbps", "6,02%", "79,81%", "6,85% / 5,35%", "11,16%", "59,08%", "22,32%"],
            ["G.711 A-law (8 kHz)", "6,11%", "83,22%", "5,18% / 6,68%", "12,18%", "63,28%", "25,00%"],
            ["AMR-NB 12,2 kbps", "4,88%", "83,98%", "5,40% / 4,23%", "11,61%", "65,57%", "19,64%"],
        ],
        col_widths_cm=[3.4, 2.0, 2.0, 2.8, 2.0, 1.9, 1.9],
        right_cols={1, 2, 4, 5, 6},
        center_cols={3},
        font_size=10.5,
    )
    add_figure(
        doc,
        ASSETS / "full_img04.png",
        "Hình 3.8: Ước lượng điểm EER và khoảng tin cậy 95% (Speaker-Cluster Bootstrap) trên các giao thức P2, P3 và P4",
        max_width_cm=15.0,
        max_height_cm=6.8,
    )
    add_figure(
        doc,
        ASSETS / "full_img11.png",
        "Hình 3.9: Ma trận nhầm lẫn chuẩn hóa theo hàng của v1.0.0 tại ngưỡng vận hành S = 0 trên P2 Seen, P2 VieNeu và P4 gộp",
        max_width_cm=15.4,
        max_height_cm=5.8,
    )
    add_figure(
        doc,
        ASSETS / "full_img12.png",
        "Hình 3.10: Đường cong ROC, Precision–Recall, DET theo giao thức và điểm giao EER của P2 Seen",
        max_width_cm=14.8,
        max_height_cm=9.2,
    )
    add_body(
        doc,
        "Phân tích chi tiết năm tình nguyện viên độc lập ở giao thức P4 (Bảng 3.7) cho thấy mô hình cho qua đúng 398/420 tệp thật (94,76%) và chặn 100% mẫu F5-TTS, 92,53% mẫu Unseen VieNeu-TTS và 83,47% mẫu OmniVoice CFM. Tuy nhiên, sai số phân bố không đều giữa các cá nhân: 19/22 ca báo nhầm giọng thật tập trung vào SPK_0003 (81,00% cho qua), trong khi SPK_0007 có tỷ lệ chặn OmniVoice thấp nhất (53,33%). Trên toàn bộ kho Voice_Final v8 (89.234 tệp gồm 70.174 thật và 19.060 giả), lượt quét nhất quán ghi nhận tỷ lệ phân loại đúng 95,32% (85.323/89.234, EER 5,82%).",
    )
    add_table(
        doc,
        "Bảng 3.7: Tỷ lệ nhận diện đúng (%) tại ngưỡng S = 0 theo từng tình nguyện viên ở giao thức P4",
        ["Mã người nói", "Số tệp thật (5 codec)", "Cho qua thật (%)", "Chặn F5-TTS (%)", "Chặn OmniVoice (%)", "Chặn VieNeu (%)"],
        [
            ["SPK_0003", "100", "81,00%", "100,00%", "100,00%", "100,00%"],
            ["SPK_0004", "70", "98,57%", "100,00%", "100,00%", "74,67%"],
            ["SPK_0005", "100", "100,00%", "100,00%", "78,67%", "100,00%"],
            ["SPK_0006", "50", "100,00%", "100,00%", "85,33%", "94,67%"],
            ["SPK_0007", "100", "98,00%", "100,00%", "53,33%", "93,33%"],
            ["Tổng gộp (P4)", "420", "94,76%", "100,00%", "83,47%", "92,53%"],
        ],
        col_widths_cm=[3.0, 2.8, 2.6, 2.5, 2.6, 2.5],
        right_cols={1, 2, 3, 4, 5},
        font_size=10.5,
    )
    add_body(
        doc,
        "Bảng 3.8 và Hình 3.11 đối chiếu tiến hóa giữa các thế hệ trọng số và ba chiến lược gộp điểm đa cửa sổ trên cùng 24.840 tệp Test P2. So với V7 (EER 13,72%) và V8.0 (EER 6,79%), phiên bản v1.0.0 hạ EER xuống 5,32% và giảm FNR bỏ sót giả từ 9,67% xuống 4,99%. Trên cùng trọng số v1.0.0, Consensus Asymmetric Veto đạt EER thấp nhất (5,32%) và F1 cao nhất (80,46%) so với Max thuần (EER 8,33%, bỏ sót 11,76%) và Mean thuần (EER 6,24%, báo nhầm tới 8,80%).",
    )
    add_table(
        doc,
        "Bảng 3.8: Đối sánh phiên bản mô hình và chiến lược gộp điểm trên cùng 24.840 tệp Test P2",
        ["Nhóm đối sánh", "Cấu hình kiểm thử", "Accuracy", "F1 giả", "EER", "FNR", "FPR"],
        [
            ["Tiến hóa checkpoint", "V7 (Seen: F5+VieNeu; Omni Unseen)", "85,23%", "62,39%", "13,72%", "12,78%", "15,10%"],
            ["(cùng asymmetric_veto)", "V8.0 (Layer-Wise Grafting)", "95,10%", "83,82%", "6,79%", "9,67%", "4,12%"],
            ["", "v1.0.0 (B_ce)", "93,52%", "80,46%", "5,32%", "4,99%", "6,73%"],
            ["Ablation gộp điểm", "Max-Pooling (mode='max')", "—", "79,88%", "8,33%", "11,76%", "5,34%"],
            ["(cùng trọng số v1.0.0)", "Mean-Pooling (mode='mean')", "—", "76,94%", "6,24%", "3,83%", "8,80%"],
            ["", "Consensus Asymmetric Veto", "93,52%", "80,46%", "5,32%", "4,99%", "6,73%"],
        ],
        col_widths_cm=[3.5, 4.7, 1.6, 1.6, 1.5, 1.5, 1.6],
        right_cols={2, 3, 4, 5, 6},
        font_size=10.5,
    )
    add_figure(
        doc,
        ASSETS / "w09_img14.png",
        "Hình 3.11: (A) Tiến hóa EER qua các thế hệ V7 → V8.0 → v1.0.0 trên P2; (B) Kết quả phân rã từng tình nguyện viên ở giao thức P4",
        max_width_cm=15.4,
        max_height_cm=6.2,
    )

    add_heading(doc, 3, "3.3.3 Thử nghiệm ghép cặp kênh thoại – nhiễu (16 điều kiện) và giải thích mô hình (XAI)")
    add_body(
        doc,
        "Nhằm cô lập chính xác tác động của từng biến dạng kênh ngoài năm cấu hình huấn luyện (như G.711 μ-law, mất gói 5% ở khung 20 ms, GSM 06.10, AMR-NB 4,75 kbps, nén lặp Opus 24 kbps hai lần và nhiễu cộng tính Gaussian trắng theo tỷ số SNR), đồ án chọn xác định 90 mẫu WAV gốc từ 15 người nói P2 (mỗi người 3 mẫu thật và 1 mẫu giả từ mỗi bộ sinh F5, OmniVoice, VieNeu — cân bằng 45 thật / 45 giả) rồi áp dụng lần lượt 16 điều kiện tạo 1.440 dự đoán ghép cặp (Bảng 3.9 và Hình 3.12). Kết quả chỉ ra hai phát hiện quan trọng: (1) mô hình giữ vững độ bền rất cao trước mọi chuẩn nén thoại, kể cả chuẩn ngoài tập huấn luyện như G.711 μ-law (EER 4,44%), GSM 06.10 (EER 8,89%), AMR-NB 4,75 kbps (F1 94,12%) và nén lặp Opus 24k × 2 (F1 93,33%); ngược lại, (2) khi có nhiễu trắng băng rộng ở mức SNR ≤ 20 dB, đặc biệt tại 10 dB và 0 dB, F1 sụp giảm mạnh về 8,51% và 0,00% do FNR tăng lên 95,56%–100% (mô hình bị nhiễu che lấp dấu vết tổng hợp và thiên về nhãn giọng thật).",
    )
    add_table(
        doc,
        "Bảng 3.9: Kết quả thử nghiệm ghép cặp 16 điều kiện kênh thoại, mất gói và nhiễu (N = 90 mỗi điều kiện)",
        ["Điều kiện kênh / nhiễu", "Accuracy", "F1 giả", "EER", "FPR", "FNR"],
        [
            ["WAV 16 kHz gốc", "94,44%", "94,38%", "6,67%", "4,44%", "6,67%"],
            ["Lấy mẫu lại 16 → 8 → 16 kHz", "93,33%", "93,18%", "4,44%", "4,44%", "8,89%"],
            ["G.711 A-law (8 kHz)", "91,11%", "90,70%", "6,67%", "4,44%", "13,33%"],
            ["G.711 μ-law (ngoài manifest)", "93,33%", "93,02%", "4,44%", "2,22%", "11,11%"],
            ["G.711 μ-law + mất gói 5% (20 ms)", "91,11%", "90,24%", "6,67%", "0,00%", "17,78%"],
            ["GSM 06.10 (ngoài manifest)", "90,00%", "89,16%", "8,89%", "2,22%", "17,78%"],
            ["AMR-NB 4,75 kbps (siêu nén)", "94,44%", "94,12%", "8,89%", "0,00%", "11,11%"],
            ["AMR-NB 12,2 kbps", "94,44%", "94,25%", "6,67%", "2,22%", "8,89%"],
            ["Opus 12 kbps", "94,44%", "94,25%", "8,89%", "2,22%", "8,89%"],
            ["Opus 24 kbps", "91,11%", "91,30%", "8,89%", "11,11%", "6,67%"],
            ["Opus 24 kbps nén lặp × 2", "93,33%", "93,33%", "6,67%", "6,67%", "6,67%"],
            ["Opus 48 kbps", "93,33%", "93,33%", "6,67%", "6,67%", "6,67%"],
            ["Nhiễu trắng SNR 20 dB", "61,11%", "36,36%", "26,67%", "0,00%", "77,78%"],
            ["Nhiễu trắng SNR 10 dB", "52,22%", "8,51%", "37,78%", "0,00%", "95,56%"],
            ["Nhiễu 10 dB → Opus 24 kbps", "51,11%", "4,35%", "40,00%", "0,00%", "97,78%"],
            ["Nhiễu trắng SNR 0 dB", "50,00%", "0,00%", "55,56%", "0,00%", "100,00%"],
        ],
        col_widths_cm=[6.5, 1.9, 1.9, 1.9, 1.9, 1.9],
        right_cols={1, 2, 3, 4, 5},
        font_size=10.0,
        source_note="Nguồn: out/bao_cao_tong_hop/results/experiments/channel_metrics.csv (90 mẫu ghép cặp, 45 thật / 45 giả).",
    )
    add_figure(
        doc,
        PLOTS / "paired_channel_study.png",
        "Hình 3.12: Biến thiên F1 và EER của v1.0.0 qua 16 điều kiện kênh nén, mất gói và nhiễu SNR ghép cặp",
        max_width_cm=15.0,
        max_height_cm=7.2,
    )
    add_body(
        doc,
        "Để lý giải cơ chế ra quyết định nội tại của mạng, đồ án trích xuất đồng thời dạng sóng, phổ Mel và bản đồ kích hoạt Grad-CAM (tính theo gradient hiệu hai logit tại khối tích chập 2D cuối cùng của back-end AASIST) cho mẫu giọng giả (Hình 3.13) và mẫu giọng thật (Hình 3.14), kết hợp chiếu giảm chiều t-SNE trên không gian embedding 320 chiều của 90 mẫu WAV theo từng nguồn sinh (Hình 3.15). Quan sát trên t-SNE cho thấy cụm giọng thật tách biệt rõ rệt khỏi cụm F5-TTS và phần lớn OmniVoice, trong khi một bộ phận mẫu VieNeu-TTS nằm sát biên vùng giọng thật — nhất quán trực tiếp với tỷ lệ bỏ sót FNR 21,16% của VieNeu tại ngưỡng 0. Ngoài ra, nghiên cứu thăm dò Leave-One-Speaker-Out (LOSO 4 fold, 48 lượt chạy ở giai đoạn W05) cũng xác nhận rằng việc tinh chỉnh trực tiếp bằng dữ liệu các tình nguyện viên khác tuy nâng điểm giọng thật cho người bị giữ lại nhưng làm Dev EER và APCER vượt ngưỡng an ninh ở 0/4 fold, củng cố nguyên tắc cô lập tập nghiệm thu 5 tình nguyện viên.",
    )
    add_figure(
        doc,
        ASSETS / "full_img13.png",
        "Hình 3.13: Phân tích XAI (dạng sóng, phổ Mel và bản đồ Grad-CAM khối tích chập cuối) trên một mẫu giọng giả (SHA-256: 010bc9014387…)",
        max_width_cm=13.2,
        max_height_cm=8.4,
    )
    add_figure(
        doc,
        ASSETS / "full_img14.png",
        "Hình 3.14: Phân tích XAI (dạng sóng, phổ Mel và bản đồ Grad-CAM khối tích chập cuối) trên một mẫu giọng thật (SHA-256: de9a523a8734…)",
        max_width_cm=13.2,
        max_height_cm=8.4,
    )
    add_figure(
        doc,
        ASSETS / "full_img15.png",
        "Hình 3.15: Trực quan hóa t-SNE không gian embedding 320 chiều của 90 mẫu WAV theo bốn nguồn (Thật, F5-TTS, OmniVoice, VieNeu-TTS)",
        max_width_cm=14.0,
        max_height_cm=7.8,
    )

    add_heading(doc, 2, "3.4 Kiểm chứng huấn luyện toàn tập ba seed và đo hiệu năng triển khai")

    add_heading(doc, 3, "3.4.1 Huấn luyện kiểm chứng ba seed trên toàn bộ 98.918 Train (Method B) và 11.401 Dev")
    add_body(
        doc,
        "Ngày 11/12/2026, nhằm kiểm định đầy đủ đường cong học theo từng epoch (Train/Dev loss, accuracy, learning rate thực của optimizer) và độ ổn định khi thay đổi seed ngẫu nhiên trên quy mô dữ liệu đầy đủ, đồ án thực hiện ba lượt huấn luyện độc lập với các seed 42, 137 và 2718 trên GPU NVIDIA RTX 3050 Laptop (tổng thời gian 6,78 giờ cho 9 epoch). Mỗi lượt sử dụng toàn bộ 98.918 dòng Train (Method B) và 11.401 dòng Dev của manifest phát hành v1.0.0, khởi tạo từ trọng số v1.0.0 (do checkpoint V5 cũ đã được dọn khỏi kho cục bộ), chạy 1 epoch Pha 1 khóa encoder (lr = 10<sup>−4</sup>) và 2 epoch Pha 2 mở encoder (lr<sub>SSL</sub> = 10<sup>−6</sup>, lr<sub>backend</sub> = 10<sup>−5</sup>) với AdamW, AM-Softmax (s = 30, m = 0,20), batch 8 tích lũy 2 bước và lưu cả best_model.pt lẫn last_model.pt.",
    )
    add_body(
        doc,
        "Đường cong mất mát và độ chính xác theo từng epoch (Hình 3.16 và Hình 3.17; số liệu chi tiết 9 epoch tại Phụ lục 2) bộc lộ một hiện tượng nhất quán trên cả ba seed: Train loss giảm đều từ khoảng 0,154–0,163 xuống 0,079–0,093 và Train accuracy đạt 99,52%–99,59%, nhưng Dev loss lại tăng mạnh khi mở encoder từ epoch 1 sang epoch 2–3 (từ 1,00–1,80 lên 3,63–6,19), tạo khoảng cách Train–Dev accuracy lên tới 15,34–27,32 điểm phần trăm. Diễn biến này cung cấp bằng chứng định lượng rõ ràng về hiện tượng quá khớp (overfitting) khi tiếp tục tinh chỉnh thêm sau bản phát hành đã hội tụ; do đó, quy tắc chọn checkpoint theo Dev EER thấp nhất tự động chọn epoch 1 cho cả ba seed (Dev EER lần lượt 6,27%, 6,01% và 5,69%; Hình 3.18 và Hình 3.19).",
    )
    add_figure(
        doc,
        FULL_PLOTS / "loss_curve.png",
        "Hình 3.16: Đường cong Train loss và Dev loss (AM-Softmax) qua 3 epoch của ba seed trên toàn bộ 98.918 Train (Method B) và 11.401 Dev",
        max_width_cm=15.0,
        max_height_cm=6.8,
    )
    add_figure(
        doc,
        FULL_PLOTS / "accuracy_curve.png",
        "Hình 3.17: Đường cong Train accuracy và Dev accuracy tại ngưỡng S = 0 qua 3 epoch của ba seed toàn tập",
        max_width_cm=15.0,
        max_height_cm=6.8,
    )
    add_figure(
        doc,
        FULL_PLOTS / "learning_rate.png",
        "Hình 3.18: Lịch trình tốc độ học thực tế (learning rate của backend và encoder SSL) ghi trực tiếp từ bộ tối ưu AdamW",
        max_width_cm=15.0,
        max_height_cm=6.4,
    )
    add_figure(
        doc,
        ASSETS / "v1_training_curves.png",
        "Hình 3.19: Diễn biến Dev EER theo từng epoch trên 11.401 dòng Dev của ba seed (cả ba đều đạt tối ưu tại epoch 1)",
        max_width_cm=15.0,
        max_height_cm=6.4,
    )
    add_body(
        doc,
        "Bốn trọng số (checkpoint phát hành v1.0.0 và ba checkpoint tốt nhất của seed 42, 137, 2718) được chấm đồng bộ trên cùng 24.840 tệp Test P2 Seen với cùng quy trình đa cửa sổ asymmetric_veto (63.920 dự đoán được kiểm khớp SHA-256 từng dòng) và kiểm tra độ nhạy trên 15.565 dòng vai trò eval sau khi lọc bỏ toàn bộ câu văn bản chuẩn hóa xuất hiện trong Train hoặc Dev (Bảng 3.10 và Hình 3.20). Kết quả đối chứng theo năm kênh truyền được trình bày ở Bảng 3.11.",
    )
    add_table(
        doc,
        "Bảng 3.10: Đối chứng v1.0.0 và ba seed toàn tập trên 24.840 tệp Test gốc và 15.565 dòng eval sau lọc văn bản",
        ["Trọng số", "F1 giả (15.980)", "EER (15.980)", "FNR (15.980)", "FPR (15.980)", "AUC", "F1 / EER sau lọc (15.565)"],
        [
            ["v1.0.0 phát hành", "80,46%", "5,32%", "4,99%", "6,73%", "0,9801", "80,66% / 5,32%"],
            ["Seed 42 (Ep 1)", "83,26%", "6,64%", "8,06%", "4,73%", "0,9784", "83,43% / 6,70%"],
            ["Seed 137 (Ep 1)", "84,76%", "6,41%", "7,08%", "4,30%", "0,9779", "84,93% / 6,47%"],
            ["Seed 2718 (Ep 1)", "86,48%", "6,97%", "12,69%", "2,39%", "0,9745", "86,55% / 7,01%"],
            ["Trung bình 3 seed (±SD)", "84,83% (±1,61)", "6,68% (±0,28)", "9,28%", "3,81%", "0,9769", "84,97% / 6,73%"],
        ],
        col_widths_cm=[3.5, 2.2, 2.0, 1.9, 1.9, 1.5, 3.0],
        right_cols={1, 2, 3, 4, 5},
        center_cols={6},
        font_size=10.0,
        source_note="Nguồn: out/bao_cao_tong_hop/results/retraining_full/test_comparison.csv (11/12/2026). KTC 95% ghép cặp cho ΔF1 trung bình: [−0,95; +8,10] điểm phần trăm.",
    )
    add_figure(
        doc,
        ASSETS / "v1_codec_eer.png",
        "Hình 3.20: So sánh F1 lớp giả và EER (kèm khoảng tin cậy 95% theo 15 cụm người nói) giữa v1.0.0 và ba seed toàn tập",
        max_width_cm=15.0,
        max_height_cm=6.8,
    )
    add_table(
        doc,
        "Bảng 3.11: So sánh F1 lớp giả (%) theo năm kênh truyền giữa v1.0.0 và ba seed toàn tập",
        ["Kênh truyền (Test P2)", "Số tệp", "v1.0.0", "Seed 42", "Seed 137", "Seed 2718"],
        [
            ["WAV 16 kHz (Clean)", "3.238", "80,04%", "82,45%", "85,57%", "86,00%"],
            ["Zalo AAC 76 kbps", "3.238", "75,84%", "80,62%", "79,92%", "86,32%"],
            ["Zalo Opus 24 kbps", "3.238", "79,81%", "82,09%", "84,03%", "85,08%"],
            ["G.711 A-law (8 kHz)", "3.133", "83,22%", "86,25%", "87,94%", "87,83%"],
            ["AMR-NB 12,2 kbps", "3.133", "83,98%", "85,13%", "86,89%", "87,21%"],
        ],
        col_widths_cm=[4.5, 2.0, 2.3, 2.4, 2.4, 2.4],
        right_cols={1, 2, 3, 4, 5},
        font_size=10.5,
    )
    add_body(
        doc,
        "Hai kết luận thực nghiệm rút ra từ đợt kiểm chứng toàn tập rất rõ ràng: (1) chênh lệch giữa tập gốc 24.840 dòng và tập 15.565 dòng sau khi lọc hoàn toàn câu văn bản trùng là cực nhỏ (EER v1.0.0 chỉ đổi từ 5,32% sang 5,32%, F1 đổi từ 80,46% sang 80,66%), chứng tỏ 38 câu trùng văn bản không làm méo xu hướng đánh giá; và (2) dù trung bình ba seed có F1 cao hơn (+4,37 điểm phần trăm, nhưng KTC 95% [−0,95; +8,10] chứa 0 nên chưa có ý nghĩa thống kê chắc chắn ở mức 5%) do giảm FPR từ 6,73% xuống 3,81%, chúng lại đánh đổi bằng việc làm tăng EER (6,68% so với 5,32%) và tăng gần gấp đôi tỷ lệ bỏ sót giọng giả FNR (9,28% so với 4,99%). Vì bài toán chống lừa đảo ưu tiên thấp nhất tỷ lệ bỏ sót giọng giả và EER tổng thể, checkpoint phát hành v1.0.0 (out/v095_expanded/B_ce/best_model.pt) tiếp tục được giữ làm trọng số phục vụ chính thức.",
    )

    add_heading(doc, 3, "3.4.2 Hiệu năng triển khai CPU/GPU, kiểm thử đầu cuối và dự toán chi phí AWS")
    add_body(
        doc,
        "Hiệu năng suy luận được đo độc lập trên Windows 11 (CPU AMD Ryzen 5 6600H giới hạn 4 luồng PyTorch, RAM khả dụng 15,2 GiB và GPU NVIDIA RTX 3050 Laptop 4 GiB) bằng 30 lượt chạy luân phiên trên hai mẫu chuẩn (5,12 giây và 1,675 giây) sau 4 lượt làm nóng (Bảng 3.12). Tệp trọng số chiếm 361,85 MiB; hệ số thời gian thực RTF trung vị đạt 0,1453 trên CPU và 0,0132 trên GPU (đều thấp hơn 1 rất nhiều), còn kiểm thử POST /api/v1/predict qua FastAPI TestClient trên CPU đạt trung vị 389,6 ms (P95 = 512,7 ms) bao gồm cả trích phổ Mel và dựng JSON.",
    )
    add_table(
        doc,
        "Bảng 3.12: Đo đạc hiệu năng suy luận, thời gian nạp mô hình và bộ nhớ tiêu thụ trên CPU và GPU",
        ["Thiết bị", "Forward P50 (ms)", "Pipeline P50 (ms)", "Pipeline P95 (ms)", "RTF P50", "Thời gian nạp (s)", "RSS đỉnh (MiB)"],
        [
            ["CPU (4 luồng)", "476,4", "476,8", "731,7", "0,1453", "0,397", "1.252,5"],
            ["GPU (RTX 3050)", "41,0", "41,4", "60,3", "0,0132", "0,462", "1.615,6"],
        ],
        col_widths_cm=[2.8, 2.3, 2.4, 2.4, 1.8, 2.2, 2.1],
        right_cols={1, 2, 3, 4, 5, 6},
        font_size=10.5,
        source_note="Nguồn: out/bao_cao_tong_hop/results/performance/ (60 lượt trực tiếp + 10 lượt FastAPI TestClient).",
    )
    add_body(
        doc,
        "Kiểm thử chức năng đầu cuối ngày 11/12/2026 trên chính trọng số v1.0.0 xác nhận cả giao diện Web (Microsoft Edge qua HTTP loopback) và Telegram Bot (@vitruevoice_tai_bot qua mạng thực) đều trả đúng nhãn và khớp tiền tố SHA-256 cho cả mẫu thật và mẫu giả Zalo Opus 24 kbps (Bảng 3.13). Trong phép kiểm thử qua mạng Telegram, mẫu giả xử lý trong 0,74 giây (tổng 3,07 giây gồm tải tệp), nhưng ca mẫu thật ghi nhận thời gian xử lý 17,09 giây (tổng 20,45 giây) — vượt trần 3,0 giây ở một lượt đơn lẻ trên Bot đang vận hành CPU và được ghi nhận thẳng thắn làm hạng mục cần tối ưu đường tải/suy luận bất đồng bộ. Bảng 3.14 tổng hợp toàn diện tiến bộ Trước–Sau của đồ án.",
    )
    add_table(
        doc,
        "Bảng 3.13: Tổng hợp các phép đo độ trễ đa phạm vi và kiểm thử đầu cuối Web / Telegram (11/12/2026)",
        ["Phạm vi đo", "Quy mô", "Kết quả thực đo", "Diễn giải phạm vi"],
        [
            ["Nghe mù tai người (W02)", "72 lượt (6 người)", "Trung vị 5,31 s", "Mốc Trước của thao tác nghe phân biệt trực tiếp."],
            ["Benchmark API chuẩn", "30 lượt liên tiếp", "Trung vị 1,101 s", "Phép đo NFR-1 chuẩn (benchmarks/latency_benchmark.csv)."],
            ["Nhật ký vận hành cục bộ", "299 lượt (W06–W09)", "P50 0,5717 s · P90 1,8623 s", "Nhật ký ẩn danh SHA-256 (benchmarks/latency_log.json)."],
            ["Web Edge (11/12/2026)", "2 tệp (Thật & Opus giả)", "2,108 s (Thật) · 0,512 s (Giả)", "Đúng nhãn, hiển thị đủ phổ Mel và SHA-256."],
            ["Telegram Bot cục bộ", "10 lượt mô phỏng CPU", "Trung vị 0,872 s (10/10 đúng)", "Đo handler đầy đủ từ tải RAM đến dựng phản hồi."],
            ["Telegram Bot thực tế (11/12)", "2 tệp gửi qua mạng", "17,09 s (Thật) · 0,74 s (Giả)", "Đúng nhãn cả 2 tệp; ca mẫu thật vượt mốc 3 s cần tối ưu."],
        ],
        col_widths_cm=[3.8, 3.0, 4.0, 5.2],
        font_size=10.5,
    )
    add_table(
        doc,
        "Bảng 3.14: Bảng đối sánh Trước – Sau tổng hợp toàn bộ đồ án VieTrueVoice",
        ["Chỉ số / Vấn đề kỹ thuật", "Trước (Mốc ban đầu / Khi lỗi)", "Sau (Đo thực tế trên v1.0.0)", "Tệp bằng chứng"],
        [
            ["1. EER tập Test 15 SPK (P2)", "34,72% lỗi nghe mù (72 lượt)", "5,32% EER [3,00–8,62%] (Chặn 95,01%)", "human_baseline_metrics.csv, evaluation_metrics.json"],
            ["2. Unseen TTS VieNeu (H2)", "21,88%–26,34% EER (Checkpoint B W05)", "P2: 11,29% · P3: 12,00% · P4: 6,90%", "v094_fair_benchmark_protocol.json, evaluation_metrics.json"],
            ["3. Độ bền nén kênh (CH1)", "Nhánh A: AMR 28,06% · G.711 28,13%", "Nhánh B: AMR 16,70% (−40,46%) · G.711 14,75% (−47,55%)", "v094_fair_benchmark_protocol.json (P1)"],
            ["4. Độ trễ xác thực (NFR-1)", "5,31 s (tai người); 8–14 phút (gọi tay)", "1,101 s (30 lượt API) · 0,5717 s (299 log)", "latency_benchmark.csv, latency_log.json"],
            ["5. Lỗi WebRTC & Bot Noise-Gate", "Mic Chrome: −25,39 (SPOOF); Bot SPK_0001: 46,7%", "Mic PCM mộc: +17,11..+22,74; Bot dither: SPK_0001 100%, 5-SPK 95,8%", "audio-recorder.js, src/app/bot.py, commit e431032"],
        ],
        col_widths_cm=[3.5, 4.0, 4.7, 3.8],
        font_size=10.0,
    )
    add_body(
        doc,
        "Cuối cùng, vận dụng tri thức AWS Academy Cloud Architecting, Bảng 3.15 trình bày dự toán chi phí vận hành tại khu vực Singapore (ap-southeast-1, tỷ giá 25.400 VNĐ/USD) kèm chính sách S3 Lifecycle xóa tệp tạm sau 24 giờ, và Bảng 3.16 tóm tắt Sổ tay xử lý sự cố vận hành thực tế (Troubleshooting Runbook).",
    )
    add_table(
        doc,
        "Bảng 3.15: Dự toán chi phí vận hành trên hạ tầng đám mây AWS (Region Singapore ap-southeast-1)",
        ["Dịch vụ AWS", "100 user/ngày (~15k req/tháng)", "1.000 user/ngày (~150k req/tháng)", "10.000 user/ngày (~1,5M req/tháng)"],
        [
            ["Compute (Amazon EC2)", "1× t3.large CPU ($60,74)", "1× g4dn.xlarge Spot T4 ($114,24)", "Auto Scaling 1–3× g4dn.xlarge Spot ($295,68)"],
            ["ECR + S3 Lifecycle 24h + ALB", "ECR $0,50 · S3 $0,05 · ALB $0", "ECR $0,50 · S3 $0,35 · ALB $0", "ECR $0,50 · S3 $2,50 · ALB $22,26"],
            ["CloudWatch + Data Transfer", "CW $2,50 · Net $0,45", "CW $6,80 · Net $4,05", "CW $24,50 · Net $36,00"],
            ["Tổng chi phí dự toán / tháng", "~$64,24 (~1,63 triệu VNĐ)", "~$125,94 (~3,20 triệu VNĐ)", "~$381,44 (~9,69 triệu VNĐ)"],
            ["Đơn giá bình quân / lượt", "~109 VNĐ / lượt", "~21 VNĐ / lượt", "~6,5 VNĐ / lượt"],
        ],
        col_widths_cm=[4.0, 4.0, 4.0, 4.0],
        font_size=10.0,
        source_note="Nguồn: deploy/aws/pricing_calculator_w08.md (ước tính cấu hình AWS Pricing Calculator; chạy cục bộ/VPS miễn phí tốn 0 VNĐ).",
    )
    add_table(
        doc,
        "Bảng 3.16: Sổ tay xử lý sự cố vận hành thực tế (Troubleshooting Runbook)",
        ["Mã sự cố & Triệu chứng", "Nguyên nhân gốc", "Khắc phục nhanh (< 3 phút)", "Phòng ngừa lâu dài"],
        [
            ["INC-01: CUDA OOM khi chạy Live Clone", "Chạy đồng thời nhiều luồng OmniVoice CFM trên GPU 4 GB.", "docker compose restart api; gọi torch.cuda.empty_cache().", "Khóa mặc định VTV_ENABLE_LIVE_CLONE=false trên VPS."],
            ["INC-02: Telegram Bot ngừng phản hồi", "Mất kết nối mạng, token sai hoặc tiến trình container dừng.", "Kiểm tra docker logs, biến .env và restart dịch vụ.", "Hợp nhất 1 tiến trình scripts/run_vps.py + restart: unless-stopped."],
            ["INC-03: Ghi âm mic báo nhầm SPOOF", "WebRTC/OS Noise-Gate cắt phẳng khoảng nghỉ về 0.", "Xác minh noiseSuppression=false và VOICE_NOTE_DITHER_STD=0,0012.", "Giữ mặc định thu PCM mộc trên Web và micro-dither trên Bot."],
            ["INC-04: Gửi tệp giả đuôi hoặc flood API", "Tệp không hợp lệ đổi đuôi .wav hoặc gửi liên tiếp tần suất cao.", "audio_loader.py chặn Magic Bytes trả HTTP 400; chặn IP.", "Container non-root appuser + giới hạn tần suất WAF/gateway."],
        ],
        col_widths_cm=[3.5, 4.1, 4.2, 4.2],
        font_size=10.0,
    )

    add_heading(doc, 3, "3.4.3 Mở rộng dữ liệu đạt chuẩn 4/4 cổng và Ablation Study VieTrueVoice v1.0 (24/12/2026)")
    add_body(
        doc,
        "Nhằm khắc phục triệt để hạn chế trùng lặp văn bản và các bản clone chưa được đo lại 4 cổng của V8 gốc, đồ án triển khai đợt mở trần dữ liệu hoàn chỉnh trên hai nguồn công khai VIVOS và toàn bộ Common Voice 8.0 (tuyệt đối không đưa 5 tình nguyện viên P4 lên cloud hay vào Train/Dev). Bộ kiểm tra 4 cổng được siết chặt theo đặc tả: G1 (WER ≤ 15%, CER ≤ 8%), G2 (cosine ECAPA so với tâm 4 câu enroll ≥ ngưỡng riêng T<sub>spk</sub> ∈ [0,4905; 0,62]), G3 (không NaN/Inf, dài ≥ 1,0 s, RMS ≥ 0,01, Peak ≤ 0,999), và G4 (lệch F0 ≤ 30%, |ΔCV<sub>F0</sub>| ≤ 0,12 và bước nhảy tương đối jump_excess = max(0, synth_jumps − ref_jumps) ≤ 0,18 — khắc phục lỗi ngưỡng tuyệt đối loại nhầm cả giọng người thật tiếng Việt). Riêng đầu vào tokenizer của OmniVoice được chuẩn hóa chữ hoa/thường và dấu chấm cuối câu qua normalize_omnivoice_text() (giữ nguyên văn bản gốc khi chấm G1), giúp nâng tỷ lệ đạt 4/4 của VIVOS từ 0,54% lên 77,90%.",
    )
    add_body(
        doc,
        "Quá trình sinh và kiểm định thực hiện hoàn toàn bằng Google Colab, Kaggle GPU (cho F5-TTS) và GPU cục bộ RTX 3050 4 GB hai pha tách biệt (cho OmniVoice CFM và VieNeu-TTS v3 Turbo), kết thúc với 0 ngoại lệ runtime. Bảng 3.17 tổng hợp sản lượng thực đạt 4/4 cổng và kiểm định toàn vẹn bộ manifest v1.0 (100% của 148.699 tệp âm thanh đọc được, 0 trùng SHA-256 clean_16khz giữa mọi cặp split, Hard Text-Disjoint theo thứ tự Test > Dev > Train).",
    )
    add_table(
        doc,
        "Bảng 3.17: Sản lượng mở trần 4/4 cổng và cấu trúc manifest VieTrueVoice v1.0 (5 kênh codec)",
        ["Bộ sinh / Tập dữ liệu", "Clean cũ", "Đã thử", "Đạt 4/4", "Tỷ lệ (%)", "Dòng 5 kênh", "Speaker / Top speaker (%)"],
        [
            ["F5-TTS · Train Seen", "742", "8.459", "6.630", "78,38%", "33.150", "52 · CV_21f3 (21,86%)"],
            ["OmniVoice CFM · Train Seen", "738", "8.459", "6.081", "71,89%", "30.405", "49 · CV_21f3 (23,29%)"],
            ["VieNeu · Test Unseen (H2)", "224", "2.806", "2.221", "79,15%", "11.105", "19 · VIVOSSPK17 (10,99%)"],
            ["Tổng spoof mở rộng (gốc)", "1.704", "19.724", "14.932", "75,70%", "74.660", "14.932 SHA-256 duy nhất"],
            ["train_v095_B_capped (Method B)", "—", "—", "—", "—", "98.918 (116,68 h)", "CV_21f3 cap 300/TTS (5,75% spoof)"],
            ["train_v095_A_uncapped (Method A)", "—", "—", "—", "—", "110.233 (130,45 h)", "CV_21f3 22,56% spoof"],
            ["dev_v095 / test_v095_expanded", "—", "—", "—", "—", "11.401 / 24.840", "12,59 h / 23,45 h · 0 trùng text"],
        ],
        col_widths_cm=[4.2, 1.3, 1.4, 1.4, 1.5, 2.5, 3.7],
        right_cols={1, 2, 3, 4},
        center_cols={5},
        font_size=8.8,
        source_note="Nguồn: outputs_local/manifests/v095/integrity_report.json (23/12/2026). Lọc Hard Text-Disjoint loại 105 spoof, 217 bona Train và 49 Dev.",
    )
    add_body(
        doc,
        "Trên bộ manifest mới, đồ án thực hiện Ablation Study có kiểm soát gồm 4 mô hình: baseline v1.0.0 (giữ nguyên bản gốc), B_am (Method B cap 300/TTS + AM-Softmax s = 30, m = 0,35), B_ce (Method B cap 300/TTS + Dynamic Weighted CE w = [0,472947; 0,527053]), và A_am (Method A không cap + AM-Softmax w = [0,424401; 0,575599]). Toàn bộ ngưỡng EER được khóa chặt chỉ trên dev_v095.csv (không dùng Test VieNeu hay P4 để tune), huấn luyện 2 pha (P1 = 2 ep, P2 = 5 ep, patience = 2, batch 8 tích lũy 2, AMP) trên RTX 3050 4 GB. Kết quả đối chứng trên 6 tập đánh giá được trình bày tại Bảng 3.18.",
    )
    add_table(
        doc,
        "Bảng 3.18: Kết quả Ablation Study 4 mô hình v1.0 (ngưỡng khóa chặt chỉ trên dev_v095.csv)",
        ["Mô hình", "Dev EER", "Test v1.0 EER / AUC", "Test v1.0 F1 / Worst codec", "Common v1.0", "Common v1.0.0", "P4 gộp (1.545)"],
        [
            ["v1.0.0 (baseline)", "7,55%", "18,93% / 0,8877", "0,7872 / AAC 22,20%", "18,98%", "10,25%", "10,84%"],
            ["B_am (B + AM-Softmax)", "6,00%", "13,18% / 0,9410", "0,8560 / AAC 15,85%", "13,21%", "8,63%", "11,78%"],
            ["B_ce (★ Chốt v1.0)", "5,32%", "11,29% / 0,9532", "0,8657 / AAC 13,81%", "11,35%", "7,28%", "10,24%"],
            ["A_am (A + AM-Softmax)", "5,64%", "17,65% / 0,9046", "0,7932 / AAC 20,64%", "17,66%", "10,70%", "12,66%"],
        ],
        col_widths_cm=[3.2, 1.4, 2.8, 3.1, 1.9, 1.8, 1.8],
        right_cols={1, 4, 5, 6},
        center_cols={2, 3},
        font_size=8.8,
        source_note="Nguồn: out/v095_expanded/eval_ablation_4models.json (24/12/2026). Ngưỡng khóa Dev: v1.0.0 = −6,253; B_am = −22,240; B_ce = −11,536; A_am = −15,822.",
    )
    add_body(
        doc,
        "Ba kết luận thực nghiệm rút ra rõ ràng từ Bảng 3.18: (1) ứng viên v1.0 B_ce thắng toàn diện trên 5/6 tập kiểm thử, kéo EER Unseen VieNeu-TTS v3 Turbo từ 18,93% xuống 11,29% (giảm 7,64 điểm phần trăm, tương đương 40,4% tương đối, đạt xa mục tiêu H2 ≤ 15%), hạ worst codec (Zalo AAC 76 kbps) từ 22,20% xuống 13,81%, giảm FNR xuống 3,76%, và cải thiện cả bộ P4 (10,84% → 10,24%, AUC 0,9574, Macro F1 0,8809); (2) việc giới hạn speaker chiếm ưu thế CV_21f3ee0b392a8c90 ở 300 Clean/TTS (B_am vs A_am) giúp giảm mạnh EER Unseen 4,47 điểm phần trăm (17,65% → 13,18%); và (3) với cùng dữ liệu cân bằng B, Dynamic Weighted CE (B_ce) vượt trội nhất quán so với AM-Softmax (B_am) trên mọi tập (11,29% vs 13,18% trên Unseen VieNeu; 5,32% vs 6,00% trên Dev; 10,24% vs 11,78% trên P4). Tại ngưỡng tối ưu EER của Dev (−11,536), FPR (APCER) trên test_v095_expanded còn ở mức 24,27%, nên bản triển khai trực tuyến được cấu hình đúng ngưỡng vận hành −11,536 đã khóa trên Dev để khớp với các số liệu EER/FPR/FNR ở trên.",
    )


# ---------------------------------------------------------------------------
# CHƯƠNG 4. KẾT LUẬN VÀ KIẾN NGHỊ
# ---------------------------------------------------------------------------
def build_chapter_4(doc: docx.Document) -> None:
    add_heading(doc, 1, "CHƯƠNG 4. KẾT LUẬN VÀ KIẾN NGHỊ")

    add_heading(doc, 2, "4.1 Kết luận theo các câu hỏi nghiên cứu")
    add_body(
        doc,
        "Đồ án VieTrueVoice đã hoàn thành trọn vẹn chu trình nghiên cứu, thiết kế, xây dựng dữ liệu, huấn luyện đối chứng, kiểm chứng tái lập ba seed và đóng gói ứng dụng phát hiện giọng nói giả tiếng Việt qua kênh thoại nén. Căn cứ trên hệ thống thực nghiệm P1–P4 và kiểm chứng toàn tập ngày 11/12/2026, đồ án đưa ra các kết luận sau:",
    )
    add_bullet(
        doc,
        "Trả lời CH1 và kiểm chứng Giả thuyết H1 (ĐẠT): ",
        "Huấn luyện SSL-AASIST kết hợp mô phỏng kênh nén thoại và tăng cường RawBoost giúp giảm tương đối 40,46% EER trên AMR-NB (28,06% → 16,70%) và 47,55% EER trên G.711 A-law (28,13% → 14,75%) với khoảng tin cậy 95% tách rời hoàn toàn (vượt tiêu chí ≥ 30%). Trên tập kiểm thử In-domain P2 (15 người nói tách biệt, 24.840 tệp qua năm kênh truyền), phiên bản v1.0.0 đạt EER 5,32% [3,00%–8,62%] (cả 5/5 kênh nằm trong khoảng 4,88%–6,11%, đạt mục tiêu ≤ 8,0% theo ước lượng điểm), chặn 95,01% mẫu giả và đạt ROC-AUC 0,9801.",
    )
    add_bullet(
        doc,
        "Trả lời CH2 và kiểm chứng Giả thuyết H2 (ĐẠT theo ước lượng điểm, kèm cảnh báo vận hành): ",
        "Trên công cụ tổng hợp chưa từng thấy khi huấn luyện là VieNeu-TTS v3 Turbo, phiên bản v1.0.0 đạt EER 11,29% trên P2 (15 người nói Test), 12,00% trên P3 (15 người nói Dev) và 6,90% trên P4 (5 tình nguyện viên), đều đạt ngưỡng ≤ 15,0% theo ước lượng điểm. Tuy nhiên, cận trên khoảng tin cậy 95% của P2 và P3 vượt 15% (17,14% và 17,09%) và tỷ lệ bỏ sót tại ngưỡng S = 0 trên P2 đạt 21,16%. Do đó, hệ thống phát huy đúng vai trò là công cụ sàng lọc và cảnh báo hỗ trợ quyết định; với các giao dịch tài chính lớn, kết quả giọng thật vẫn cần đối chiếu thêm qua kênh liên lạc độc lập.",
    )
    add_bullet(
        doc,
        "Mở rộng dữ liệu v1.0 và chốt ứng viên B_ce (24/12/2026 — ĐẠT H2 vượt trội): ",
        "Sau khi siết chặt 4 cổng (G4 tương đối jump_excess ≤ 0,18), vá lỗi chữ IN HOA VIVOS cho OmniVoice, sinh mới 14.932 bản Clean 4/4 (74.660 dòng 5 kênh, 0 trùng SHA-256) và hoàn tất Ablation Study 4 mô hình, ứng viên chính thức v1.0 B_ce (cap CV_21f3ee0b392a8c90 300/TTS + Dynamic Weighted CE) giảm mạnh EER Unseen VieNeu từ 18,93% xuống 11,29% (−7,64 điểm phần trăm, −40,4% tương đối), giảm Dev EER xuống 5,32%, Common v1.0.0 xuống 7,28% và P4 gộp xuống 10,24% (416/416 bài kiểm thử pytest xanh). Hệ thống trực tuyến (Modal/Vercel/HF Hub) đã được triển khai đồng bộ với checkpoint v1.0 B_ce (SHA-256: 1768bc6b...df1e) ở ngưỡng vận hành 0,0.",
    )
    add_bullet(
        doc,
        "Về khả năng đáp ứng thời gian thực (NFR-1 — ĐẠT chuẩn benchmark): ",
        "Hệ thống đạt trung vị 1,101 giây trên 30 lượt chuẩn API, 0,5717 giây trên 299 lượt nhật ký cục bộ, 476,8 ms (RTF 0,1453) trên CPU 4 luồng và 41,4 ms (RTF 0,0132) trên GPU RTX 3050, đáp ứng mục tiêu ≤ 3,0 giây.",
    )

    add_heading(doc, 2, "4.2 Các đóng góp chính của đồ án")
    add_bullet(doc, "Đóng góp 1 — Kho dữ liệu tiếng Việt nén đa kênh đối xứng và kiểm soát chất lượng: ", "Hoàn thiện kho Voice_Final gồm 103.189 tệp âm thanh qua năm chuẩn nén viễn thông/OTT từ ba nguồn giọng thật và ba bộ sinh hiện đại (F5-TTS, OmniVoice CFM, VieNeu-TTS v3 Turbo), áp dụng bộ lọc bốn cổng chất lượng và quy trình kiểm toán chống rò rỉ minh bạch.")
    add_bullet(doc, "Đóng góp 2 — Cải tiến kiến trúc, hiệu chuẩn và suy luận thực tế: ", "Xây dựng mô hình SSL-AASIST tiếng Việt (94.830.662 tham số) kết hợp AM-Softmax, nội suy đầu phân loại Dynamic Weighted CE (B_ce), gộp đa cửa sổ Consensus Asymmetric Veto, hiệu chuẩn độ tin cậy Platt T = 6,0 cùng xử lý đặc thù cho micro WebRTC và Bot Telegram; kiểm chứng ổn định trên ba seed toàn tập (9 epoch, 98.918 Train / 11.401 Dev / 15.980 Test).")
    add_bullet(doc, "Đóng góp 3 — Sản phẩm phần mềm hoàn chỉnh và tuân thủ pháp lý sinh trắc học: ", "Đóng gói giao diện WebGL Forensics UI (/), Telegram Bot, dịch vụ FastAPI và cấu hình triển khai công khai 0đ (Vercel + Modal + Private HF Hub) không phụ thuộc tải mô hình nặng lúc khởi động, xử lý hoàn toàn trên RAM, ẩn danh log SHA-256 theo Luật 91/2025/QH15 và bảo vệ bởi 416/416 kiểm thử tự động pytest xanh.")

    add_heading(doc, 2, "4.3 Hạn chế hiện tại và mối đe dọa độ giá trị")
    add_body(
        doc,
        "Nhằm đảm bảo tính khách quan khoa học, đồ án ghi nhận thẳng thắn năm hạn chế hiện tồn:",
    )
    add_bullet(doc, "Trùng lặp một phần văn bản chuẩn hóa trên manifest gốc: ", "Dù tách biệt tuyệt đối người nói, đường dẫn và khóa base_utt, manifest v1.0.0 vẫn còn 15/38/3 câu chuẩn hóa trùng giữa các cặp split. Phân tích độ nhạy trên 15.565 dòng sau lọc xác nhận EER chỉ đổi 0,01 điểm phần trăm (5,32% → 5,32%), nhưng bộ dữ liệu mới vẫn cần áp dụng lọc Hard Text-Disjoint trước bước nhân bản codec.")
    add_bullet(doc, "Quá khớp khi tiếp tục tinh chỉnh và đánh đổi ngưỡng: ", "Kiểm chứng toàn tập ba seed cho thấy mở khóa encoder ở epoch 2–3 làm Dev loss tăng mạnh trong khi Train loss tiếp tục giảm; đồng thời tại ngưỡng S = 0, tỷ lệ bỏ sót bộ sinh chưa gặp VieNeu-TTS vẫn ở mức 21,16% trên P2.")
    add_bullet(doc, "Suy giảm mạnh dưới môi trường nhiễu nền cường độ cao: ", "Thử nghiệm 16 điều kiện ghép cặp cho thấy khi nhiễu trắng đạt SNR ≤ 10 dB, F1 lớp giả giảm mạnh xuống dưới 9% do nhiễu che lấp hoàn toàn vết tích vocoder; ca EV-10 (Kokoro hạ pitch −6st trộn mưa lớn) vẫn lọt ngưỡng.")
    add_bullet(doc, "Độ trễ mạng Bot và phạm vi kiểm định người dùng: ", "Dù benchmark chuẩn đạt dưới 1,2 giây, một lượt gửi mẫu thật thực tế qua Telegram Bot ngày 11/12/2026 ghi nhận 17,09 giây cần tối ưu luồng tải/xử lý. Ngoài ra, đồ án không thực hiện thử nghiệm Pilot với đơn vị bên ngoài và năm tình nguyện viên P4 đã từng xuất hiện trong bảng chọn hệ số α, nên cần một nhóm tình nguyện viên khóa kín hoàn toàn mới nếu mở rộng nghiên cứu sâu hơn.")
    add_bullet(doc, "Độ lệch hiệu chuẩn xác suất ngoài tập Dev: ", "Sai số hiệu chuẩn ECE của ánh xạ sigmoid(−S/6) trên P2 ở mức 10,17%–10,76%, cho thấy phần trăm tin cậy hiển thị mang ý nghĩa tham khảo tương đối hơn là xác suất hậu nghiệm tuyệt đối.")

    add_heading(doc, 2, "4.4 Kiến nghị và hướng phát triển")
    add_bullet(doc, "Bổ sung tăng cường nhiễu nền SNR thấp và mô phỏng Noise-Gate vào huấn luyện: ", "Đưa nhiễu môi trường thực tế (SNR 5–20 dB) và giả lập bộ triệt ồn điện thoại (WebRTC ANS / OS Noise-Gate) trực tiếp vào DataLoader để giảm phụ thuộc vào bước micro-dither ở tầng ứng dụng.")
    add_bullet(doc, "Mở rộng tập nghiệm thu đa vùng miền và nhiều bộ sinh OOD hơn: ", "Thu thập nhóm tình nguyện viên khóa kín mới cân bằng ba miền Bắc – Trung – Nam, lọc Hard Text-Disjoint triệt để ngay từ đầu và bổ sung thêm nhiều bộ sinh TTS/Voice Conversion thế hệ mới để thu hẹp khoảng tin cậy EER của CH2.")
    add_bullet(doc, "Tối ưu suy luận lượng tử hóa ONNX/INT8 và hàng đợi bất đồng bộ cho Bot: ", "Chuyển đổi mô hình sang ONNX Runtime lượng tử hóa có kiểm chứng độ lệch EER để rút ngắn độ trễ CPU trên Telegram Bot, đồng thời hoàn thiện kiểm thử tải đồng thời khi triển khai thực địa.")


# ---------------------------------------------------------------------------
# TÀI LIỆU THAM KHẢO (Xếp theo thứ tự từ điển A-Z đúng chuẩn BM4)
# ---------------------------------------------------------------------------
def build_references(doc: docx.Document) -> None:
    add_heading(doc, 1, "TÀI LIỆU THAM KHẢO")
    refs = [
        "[1] Baevski, A., Zhou, Y., Mohamed, A., & Auli, M. (2020). wav2vec 2.0: A Framework for Self-Supervised Learning of Speech Representations. In Advances in Neural Information Processing Systems (NeurIPS), vol. 33, pp. 12449–12460.",
        "[2] Chen, Y., Niu, Z., Ma, Z., Deng, K., Wang, C., Zhao, J., Yu, K., & Chen, X. (2024). F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching. arXiv preprint arXiv:2410.06885.",
        "[3] Cục An toàn thông tin – Bộ Khoa học và Công nghệ (2024). Cảnh báo gia tăng lừa đảo bằng công nghệ Deepfake tại Việt Nam. https://mic.gov.vn (truy cập ngày 16/10/2026).",
        "[4] Desplanques, B., Thienpondt, J., & Demuynck, K. (2020). ECAPA-TDNN: Emphasized Channel Attention, Propagation and Aggregation in TDNN Based Speaker Verification. In Proceedings of Interspeech, pp. 3830–3834.",
        "[5] ElevenLabs (2026). AI Speech Classifier Documentation. https://elevenlabs.io/docs/product-guides/audio-tools/ai-speech-classifier (truy cập ngày 23/10/2026).",
        "[6] Federal Trade Commission (2023). Scammers use AI to enhance their family emergency schemes. https://consumer.ftc.gov (truy cập ngày 16/10/2026).",
        "[7] Géron, A. (2022). Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow, 3rd Edition. O'Reilly Media, Sebastopol, California.",
        "[8] Hiya (2024). Hiya Launches Free Web Tool To Help People Identify Deepfakes. https://www.hiya.com/press-releases/ (truy cập ngày 23/10/2026).",
        "[9] Jung, J.-w., Heo, H.-S., Tak, H., Shim, H.-j., Chung, J. S., Lee, B.-J., Yu, H.-J., & Evans, N. (2022). AASIST: Audio Anti-Spoofing Using Integrated Spectro-Temporal Graph Attention Networks. In Proceedings of IEEE ICASSP, pp. 6367–6371.",
        "[10] Jung, J.-w., Tak, H., Shim, H.-j., Heo, H.-S., Lee, B.-J., Chung, S.-W., Yu, H.-J., Evans, N., & Kinnunen, T. (2021). End-to-End Spectro-Temporal Graph Attention Networks for Speaker Verification Anti-Spoofing. In Proceedings of IEEE ICASSP, pp. 6378–6382.",
        "[11] Liu, X., Wang, X., Sahidullah, M., Patino, J., Delgado, H., Kinnunen, T., Todisco, M., & Yamagishi, J. (2023). ASVspoof 2021: Towards Spoofed and Deepfake Speech Detection in the Wild. IEEE/ACM Transactions on Audio, Speech, and Language Processing, 31, 2496–2512.",
        "[12] Lundberg, S. M., & Lee, S.-I. (2017). A Unified Approach to Interpreting Model Predictions. In Advances in Neural Information Processing Systems (NeurIPS), vol. 30, pp. 4765–4774.",
        "[13] Nguyễn Vũ Lê Bình (2021). wav2vec2-base-vietnamese-250h: Pretrained Vietnamese Speech Representation Model. https://huggingface.co/nguyenvulebinh/wav2vec2-base-vietnamese-250h.",
        "[14] Quốc hội nước CHXHCN Việt Nam (2025). Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 và Nghị định 356/2025/NĐ-CP quy định chi tiết một số điều của Luật Bảo vệ dữ liệu cá nhân.",
        "[15] Sculley, D., Holt, G., Golovin, D., Davydov, E., Phillips, T., Ebner, D., Chaudhary, V., Young, M., Crespo, J.-F., & Dennison, D. (2015). Hidden Technical Debt in Machine Learning Systems. In Advances in Neural Information Processing Systems (NeurIPS), vol. 28, pp. 2503–2511.",
        "[16] SEA-Spoof Consortium (2025). SEA-Spoof: Bridging The Gap in Multilingual Audio Deepfake Detection for South-East Asian Languages. arXiv preprint arXiv:2509.19865.",
        "[17] Tak, H., Todisco, M., Wang, X., Jung, J.-w., Yamagishi, J., & Evans, N. (2023). Automatic Speaker Verification Spoofing and Deepfake Detection Using wav2vec 2.0 and AASIST. IEEE/ACM Transactions on Audio, Speech, and Language Processing, 31, 2985–2995.",
        "[18] Valin, J.-M., Vos, K., & Terriberry, T. (2012). Definition of the Opus Audio Codec. Internet Engineering Task Force (IETF), RFC 6716.",
        "[19] VSASV / HUSTEP Lab (2024–2025). VSASV: Vietnamese Spoofing-aware Speaker Verification Dataset. https://github.com/hustep-lab/VSASV-Dataset.",
        "[20] Wang, F., Cheng, J., Liu, W., & Liu, H. (2018). Additive Margin Softmax for Face Verification. IEEE Signal Processing Letters, 25(7), 926–930.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.4
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(ref)
        set_run_font(r, size=13)


# ---------------------------------------------------------------------------
# PHỤ LỤC (Ngắn gọn hơn phần chính theo đúng quy định BM4)
# ---------------------------------------------------------------------------
def build_appendices(doc: docx.Document) -> None:
    add_heading(doc, 1, "PHỤ LỤC")

    add_heading(doc, 2, "Phụ lục 1. Hồ sơ trọng số phát hành v1.0.0 và hướng dẫn tái lập")
    add_table(
        doc,
        "Bảng PL1.1: Thông tin định danh và kiểm toàn vẹn của checkpoint phát hành v1.0.0",
        ["Thuộc tính kỹ thuật", "Giá trị xác minh trực tiếp"],
        [
            ["Đường dẫn & kích thước", "out/v095_expanded/B_ce/best_model.pt · 379.445.413 byte (361,87 MiB)"],
            ["Mã băm SHA-256", "1768bc6b73e7da03ad5af8cc45ee87ee1d29ccb1d29a742b8c4e74d7f439df1e"],
            ["Siêu dữ liệu trọng số", "branch = B_zalo_v8_1_best; candidate_name = Dynamic Weighted CE (B_ce); phase = 3; epoch = 1"],
            ["Tham số kiến trúc", "ssl_dim = 128; conv_channels = (64, 128); d_graph = 64; n_hs = 1; dropout = 0,2"],
            ["Môi trường & mã nguồn", "Python 3.12, PyTorch 2.6, Transformers, FFmpeg · commit f2811dc (CI Run 47611120962)"],
            ["Lệnh tái lập toàn tập 3 seed", "HF_HUB_OFFLINE=1; TRANSFORMERS_OFFLINE=1; python out/bao_cao_tong_hop/results/retraining_full/code/train_full.py && evaluate_full.py"],
        ],
        col_widths_cm=[4.8, 11.2],
        font_size=10.5,
    )

    add_heading(doc, 2, "Phụ lục 2. Lịch sử huấn luyện 9 epoch (3 seed toàn tập), kiểm thử TDD và AI Eval")
    add_table(
        doc,
        "Bảng PL2.1: Lịch sử chi tiết 9 epoch của ba seed trên toàn bộ 98.918 dòng Train (Method B) và 11.401 dòng Dev",
        ["Seed", "Epoch", "Pha", "Train Loss", "Dev Loss", "Train Acc.", "Dev Acc.", "Dev EER"],
        [
            ["42", "1 (Chọn)", "1", "0,1604", "1,6233", "99,19%", "92,13%", "6,27%"],
            ["42", "2", "2", "0,1497", "5,7595", "99,24%", "73,44%", "9,55%"],
            ["42", "3", "2", "0,0817", "3,6250", "99,58%", "84,24%", "7,62%"],
            ["137", "1 (Chọn)", "1", "0,1541", "1,7981", "99,22%", "90,25%", "6,01%"],
            ["137", "2", "2", "0,1414", "2,8361", "99,28%", "86,05%", "6,42%"],
            ["137", "3", "2", "0,0929", "3,6648", "99,52%", "83,37%", "6,54%"],
            ["2718", "1 (Chọn)", "1", "0,1629", "1,0012", "99,19%", "94,44%", "5,69%"],
            ["2718", "2", "2", "0,1443", "2,9707", "99,28%", "85,17%", "6,33%"],
            ["2718", "3", "2", "0,0788", "6,1862", "99,59%", "72,27%", "8,74%"],
        ],
        col_widths_cm=[1.6, 2.1, 1.3, 2.2, 2.2, 2.2, 2.2, 2.2],
        center_cols={0, 1, 2},
        right_cols={3, 4, 5, 6, 7},
        font_size=10.0,
        source_note="Nguồn: out/bao_cao_tong_hop/results/retraining_full/training_history.csv (11/12/2026).",
    )
    add_table(
        doc,
        "Bảng PL2.2: 12 ca kiểm thử đơn vị TDD đại diện trong bộ 416/416 bài kiểm thử pytest xanh",
        ["Mã", "Phân hệ", "Tình huống kiểm thử", "Kết quả xác minh"],
        [
            ["TC-01", "Loader", "Nạp luồng WAV 16 kHz mono qua BytesIO", "ĐẠT — Đúng shape (83.200,), sr = 16 kHz"],
            ["TC-02", "Loader", "Nạp M4A Zalo có trailing moov atom", "ĐẠT — FFmpeg pipe giải mã đủ 64.000 mẫu"],
            ["TC-03", "Preproc", "Repeat Padding clip ngắn 2,1 giây", "ĐẠT — np.tile đủ 64.000 mẫu, không đệm 0"],
            ["TC-04", "Pooling", "Consensus Asymmetric Veto trên đoạn 7,5 giây", "ĐẠT — Trích 5 cửa sổ, chạy 1 forward pass"],
            ["TC-05", "Clone", "Chặn dither=True trên mẫu clone CFM", "SỬA → ĐẠT — Đưa điểm từ +23,45 về −16,69"],
            ["TC-06", "Mic DSP", "Chuẩn hóa mic WebRTC 48 kHz trước CFM", "SỬA → ĐẠT — Hết ù 50 Hz, resample 16 kHz + trim"],
            ["TC-07", "Security", "Tải tệp shell script đổi đuôi .wav", "ĐẠT — Magic Bytes từ chối HTTP 400"],
            ["TC-08", "Security", "Giả mạo chữ ký Zalo Webhook HMAC-SHA256", "ĐẠT — Chặn HTTP 403 qua hmac.compare_digest"],
            ["TC-09", "API", "POST /api/v1/predict ghi nhật ký SHA-256", "ĐẠT — HTTP 200, 0 byte âm thanh trên đĩa"],
            ["TC-10", "Bot", "Voice note bị OS Noise-Gate cắt khoảng nghỉ", "ĐẠT — Micro-dither 0,0012 cứu SPK_0001 100%"],
            ["TC-11", "VPS", "Nạp checkpoint offline bằng meta + assign=True", "ĐẠT — Khớp tensor 1e−5, 0 yêu cầu HF Hub"],
            ["TC-12", "VPS", "Khóa Live Clone công khai và dùng chung 1 model", "ĐẠT — /clone-and-audit trả 403, 1 lần nạp model"],
        ],
        col_widths_cm=[1.5, 2.0, 6.2, 6.3],
        center_cols={0},
        font_size=10.0,
    )
    add_table(
        doc,
        "Bảng PL2.3: Ba tình huống sai tiêu biểu phân tích từ bộ đánh giá AI Eval 30 ca (đạt 29/30 = 96,67%)",
        ["Tình huống sai", "Nguyên nhân gốc rễ", "Giải pháp & Trạng thái"],
        [
            ["Lỗi 1 (Đã sửa): Bỏ sót spoof hạ pitch −6 semitones", "F<sub>0</sub> bị kéo dưới 100 Hz rơi vào vùng trống phân phối tập Train ban đầu.", "Bổ sung Pitch-shift hai chiều và hàm mất mát AM-Softmax (m = 0,20)."],
            ["Lỗi 2 (Đã sửa): Báo nhầm SPK_0001 (F<sub>0</sub> ~95 Hz) và mic WebRTC/Bot", "Thiếu giọng nam siêu trầm ở Train; Noise-Gate cắt phẳng khoảng lặng về 0.", "Chuyển SPK_0001 vào Train Run 2 (93,3% đúng); tắt ANS Web và bật dither 0,0012 riêng cho Bot."],
            ["Lỗi 3 (Còn tồn tại — EV-10): Kokoro hạ pitch −6st + nhiễu mưa lớn (+2,14)", "Nhiễu mưa băng rộng che lấp méo hài dải 2–4 kHz khi cao độ bị kéo trầm.", "Ghi nhận trung thực làm ca biên nghiên cứu cho bước tăng cường nhiễu SNR thấp."],
        ],
        col_widths_cm=[4.8, 5.4, 5.8],
        font_size=10.0,
    )

    add_heading(doc, 2, "Phụ lục 3. Khai báo tổng hợp sử dụng AI và minh chứng 3 chứng chỉ AWS Academy Gói A")
    add_body(
        doc,
        "Trong suốt quá trình thực hiện đồ án (W01–W10 và đợt hoàn thiện v1.0), các công cụ AI (Antigravity Agent, Claude, Gemini) chỉ đóng vai trò trợ lý hỗ trợ tra cứu tài liệu, sinh khung mã kiểm thử TDD, hỗ trợ dàn trang CSS/Canvas và chuẩn hóa định dạng tài liệu. Mọi giả thuyết khoa học (CH1, CH2), quy tắc chống rò rỉ dữ liệu, quyết định kỹ thuật phản biện lại gợi ý của AI (ví dụ: bác bỏ huấn luyện lại khi chẩn đoán ra lỗi WebRTC squelch gating ở W07, khóa cứng VTV_ENABLE_LIVE_CLONE=false trên bản triển khai công khai ở W09, giữ checkpoint v1.0.0 làm baseline thay vì dùng các lượt tinh chỉnh quá khớp ở đợt 3 seed, và yêu cầu đối chứng thực nghiệm Ablation Study thay vì mặc định AM-Softmax tốt hơn để chọn ra B_ce ở v1.0) cùng toàn bộ 416/416 kiểm thử tự động đều do sinh viên trực tiếp thực nghiệm và chịu trách nhiệm.",
    )
    add_body(
        doc,
        "Sinh viên đã hoàn thành 100% trọn bộ ba khóa học thuộc Gói A (AWS Academy — tổng cộng 100 giờ đào tạo) với chứng nhận số Credly xác thực bên dưới:",
    )
    aws_certs = [
        (
            "Cloud_Foundations.png",
            "Hình PL3.1: Chứng nhận hoàn thành 100% khóa học AWS Academy Cloud Foundations (20 giờ, cấp ngày 19/10/2026 — Credly: https://www.credly.com/go/2rUjBbsu)",
        ),
        (
            "Cloud_Security_Foundations.png",
            "Hình PL3.2: Chứng nhận hoàn thành 100% khóa học AWS Academy Cloud Security Foundations (20 giờ, cấp ngày 27/10/2026 — Credly: https://www.credly.com/go/izYqMjPx)",
        ),
        (
            "Cloud_Architecting.png",
            "Hình PL3.3: Chứng nhận hoàn thành 100% khóa học AWS Academy Cloud Architecting (60 giờ, cấp ngày 30/10/2026 — Credly: https://www.credly.com/go/DFbUaMPl)",
        ),
    ]
    for fname, cap in aws_certs:
        cpath = CERT_DIR / fname
        if cpath.exists():
            add_figure(doc, cpath, cap, max_width_cm=13.0, max_height_cm=6.4)


    add_heading(doc, 2, "Phụ lục 4. Hồ sơ trọng số ứng viên v1.0 (B_ce) và tóm tắt Ablation Study")
    add_table(
        doc,
        "Bảng PL4.1: Thông tin định danh và siêu tham số huấn luyện của ứng viên v1.0 B_ce",
        ["Thuộc tính kỹ thuật", "Giá trị xác minh trực tiếp"],
        [
            ["Đường dẫn & mã băm SHA-256", "out/v095_expanded/B_ce/best_model.pt · 1768bc6b73e7da03ad5af8cc45ee87ee1d29ccb1d29a742b8c4e74d7f439df1e"],
            ["Dữ liệu & chống rò rỉ", "train_v095_B_capped.csv (98.918 dòng, 116,68 h) · 0 trùng text/speaker/SHA-256 với Dev/Test"],
            ["Hàm mất mát & class weights", "Dynamic Weighted CE · [0,472947, 0,527053] (52.135 spoof / 46.783 bona fide, không sampler)"],
            ["Cấu hình huấn luyện 2 pha", "batch_size = 8, accum_steps = 2 (eff = 16), AMP = True, P1 = 2 ep, P2 = 5 ep (404,6 phút)"],
            ["Epoch tốt nhất & ngưỡng Dev", "P2 Ep 5 · dev_EER = 5,32% · dev_locked_thr = −11,536 (peak VRAM 2.285 MB)"],
            ["Kiểm thử & mã nguồn", "416/416 pytest xanh (GitHub Actions CI Success) · nhánh main @ tag v1.0.0"],
        ],
        col_widths_cm=[5.0, 11.0],
        font_size=10.0,
        source_note="Nguồn: out/v095_expanded/B_ce/run_summary.json và out/v095_expanded/eval_ablation_4models.json (24/12/2026).",
    )


def build_document() -> pathlib.Path:
    doc = docx.Document()
    setup_styles(doc)

    # Fix citation indices consistency in text: verify references [1]..[20]
    # Cover Page (BM3 with border & HUTECH logo)
    build_cover_page(doc, doc.sections[0], with_border=True)

    # Sub-cover Page (Trang phụ bìa)
    sec_sub = doc.add_section(WD_SECTION.NEW_PAGE)
    build_cover_page(doc, sec_sub, with_border=False)

    # Front matter & numbered sections
    build_front_matter(doc)
    build_chapter_1(doc)
    build_chapter_2(doc)
    build_chapter_3(doc)
    build_chapter_4(doc)
    build_references(doc)
    build_appendices(doc)

    OUT_REPO.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_REPO))
    shutil.copy2(OUT_REPO, OUT_DOCS)
    print(f"Saved DOCX -> {OUT_REPO}")
    print(f"Saved DOCX -> {OUT_DOCS}")
    return OUT_REPO


if __name__ == "__main__":
    build_document()
