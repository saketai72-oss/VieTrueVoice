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
        "Toàn bộ số liệu khảo sát người dùng, phép đo nghe mù ban đầu, bộ dữ liệu đối xứng, kết quả huấn luyện đối chứng, kết quả huấn luyện đối chứng (Ablation Study) của phiên bản v1.0.0 (B_ce) và mã nguồn kiểm thử tự động trình bày trong báo cáo đều trung thực, có nguồn gốc tái lập rõ ràng và không sao chép trái phép từ công trình khác. Mọi công trình, bài báo khoa học, bộ dữ liệu mở và mã nguồn nền tảng được tham khảo đều đã được trích dẫn đầy đủ trong mục Tài liệu tham khảo.",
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
        "Sự bùng nổ của các mô hình tổng hợp tiếng nói (Text-to-Speech – TTS) thế hệ mới dựa trên kiến trúc khớp dòng (Flow Matching) và mô hình khuếch tán đã làm giảm mạnh rào cản nhân bản giọng nói tiếng Việt. Chỉ với một đoạn âm thanh tham chiếu dài 3–7 giây lấy từ mạng xã hội hoặc cuộc gọi ngắn, kẻ tấn công có thể tái tạo chất giọng, cao độ và ngữ điệu gần giống nạn nhân để thực hiện các kịch bản lừa đảo mạo danh người thân, giả danh cán bộ cơ quan chức năng hoặc chiếm đoạt tài khoản qua cuộc gọi điện thoại và tin nhắn thoại (Zalo, Messenger, Telegram).",
    )
    add_body(
        doc,
        "Thách thức lớn nhất trong thực tế Việt Nam nằm ở hiện tượng suy giảm và biến dạng kênh truyền (codec degradation). Âm thanh khi đi qua mạng di động (AMR-NB 8 kHz), điện thoại cố định (G.711 A-law) hoặc ứng dụng gọi/nhắn tin thoại (Zalo AAC-LC 76 kbps, Opus 24 kbps) bị cắt băng tần cao và xuất hiện nhiễu lượng tử hóa. Chính dải tần cao trên 4 kHz lại là nơi các mô hình phát hiện giọng giả trong phòng thí nghiệm thường dựa vào để nhận biết dấu vết bộ mã hóa âm thanh (vocoder).",
    )
    add_body(
        doc,
        "Đề tài “Phát triển VieTrueVoice: Hệ thống phát hiện giọng nói giả tiếng Việt qua kênh thoại nén dựa trên học biểu diễn tự giám sát” (phiên bản phát hành chính thức v1.0.0, mã mô hình B_ce) được xây dựng nhằm giải quyết trọn vẹn bài toán trên từ dữ liệu, mô hình lõi cho tới hệ thống suy luận trực tuyến thời gian thực.",
    )

    add_heading(doc, 3, "1.1.2 Khảo sát người dùng mục tiêu và mốc nghe mù ban đầu")
    add_body(
        doc,
        "Để xác lập mốc tham chiếu thực tế trước khi xây dựng mô hình tự động, đồ án thực hiện phép đo nghe mù (Blind Listening Baseline) trên 72 lượt nghe với 5 người dùng mục tiêu. Kết quả được tổng hợp trong Bảng 1.1 và lưu trữ tại tệp benchmarks/human_baseline_metrics.csv.",
    )
    add_table(
        doc,
        "Bảng 1.1: Mốc tham chiếu khả năng phân biệt giọng thật/giả bằng tai người (Tuần 2)",
        ["Chỉ số đo lường", "Giá trị đo thực tế", "Khoảng tin cậy / Ghi chú"],
        [
            ["Tổng số lượt nghe mù", "72 lượt", "5 người dùng mục tiêu (PV01–PV05)"],
            ["Số lượt đoán sai", "25 / 72 lượt", "Cả hai chiều bỏ sót giả và báo nhầm thật"],
            ["Tỷ lệ lỗi nghe mù", "34,72%", "Wilson CI 95%: [24,75%; 46,24%]"],
            ["Thời gian xử lý trung vị", "5,31 giây / đoạn", "Đo thủ công từ lúc nghe đến lúc chốt nhãn"],
        ],
        col_widths_cm=[5.2, 4.0, 6.8],
        source_note="Nguồn: benchmarks/human_baseline_metrics.csv (27/10/2026).",
    )

    add_heading(doc, 3, "1.1.3 Tổng quan các nghiên cứu và giải pháp hiện có")
    add_body(
        doc,
        "Các hệ thống chống giả mạo giọng nói (Audio Anti-Spoofing) phổ biến hiện nay chia thành ba hướng chính: (1) đặc trưng phổ thủ công kết hợp mô hình thống kê cổ điển như LFCC + GMM, nhạy cảm với biến dạng nén kênh; (2) mạng đồ thị chú ý không đồng nhất AASIST xử lý trực tiếp sóng âm thô [4]; và (3) học biểu diễn tự giám sát (SSL) như wav2vec 2.0 / WavLM kết hợp bộ phân loại đồ thị SSL-AASIST [1], [3], cho khả năng tổng quát hóa vượt trội qua nhiều bộ sinh TTS và kênh nén.",
    )
    add_body(
        doc,
        "Đối với tiếng Việt, rào cản lớn là thiếu các bộ dữ liệu chuẩn đối xứng có kiểm soát chặt chẽ 4 cổng chất lượng và tách biệt hoàn toàn người nói lẫn văn bản (Hard Text-Disjoint). VieTrueVoice v1.0.0 khắc phục trực tiếp khoảng trống này bằng bộ dữ liệu mở rộng 14.932 bản Clean đạt 4/4 cổng (74.660 dòng qua 5 kênh codec).",
    )

    add_heading(doc, 2, "1.2 Nhiệm vụ đồ án")

    add_heading(doc, 3, "1.2.1 Tính cấp thiết và ý nghĩa khoa học – thực tiễn")
    add_body(
        doc,
        "Xây dựng công cụ cảnh báo nhanh dấu hiệu giọng nói tổng hợp tiếng Việt qua kênh thoại nén mang lại ý nghĩa thiết thực trong việc bảo vệ người dùng trước làn sóng lừa đảo giả giọng. Về mặt khoa học, đề tài kiểm chứng thực nghiệm hai giả thuyết trọng tâm về độ bền nén kênh thoại (CH1/H1) và khả năng tổng quát hóa sang công cụ TTS chưa từng thấy (CH2/H2) trên một giao thức chống rò rỉ nghiêm ngặt.",
    )

    add_heading(doc, 3, "1.2.2 Mục tiêu, câu hỏi nghiên cứu và giả thuyết kiểm chứng")
    add_body(
        doc,
        "Đồ án hướng tới bốn mục tiêu cụ thể của phiên bản v1.0.0: (1) xây dựng bộ dữ liệu tiếng Việt nén đa kênh mở rộng đạt 4/4 cổng lọc và tách biệt tuyệt đối người nói, văn bản, mã băm SHA-256; (2) huấn luyện và thực hiện Ablation Study có kiểm soát cho kiến trúc SSL-AASIST để chọn ra mô hình v1.0.0 (B_ce); (3) đạt độ trễ suy luận cục bộ ≤ 3 giây và tuân thủ bảo mật sinh trắc học không lưu trữ âm thanh thô; (4) đóng gói và triển khai trực tuyến 0đ gồm API, WebGL Forensics UI và Telegram Bot.",
    )
    add_table(
        doc,
        "Bảng 1.2: Câu hỏi nghiên cứu, giả thuyết và tiêu chí nghiệm thu v1.0.0",
        ["Mã", "Câu hỏi nghiên cứu & Giả thuyết kiểm chứng", "Ngưỡng đạt mục tiêu"],
        [
            ["CH1 / H1", "Huấn luyện SSL-AASIST với dữ liệu mô phỏng 5 kênh nén và RawBoost có cải thiện độ bền nhận diện trên kênh băng hẹp và kênh Zalo so với không tăng cường không?", "In-domain Dev EER ≤ 8,0% và Common Disjoint EER ≤ 8,0%"],
            ["CH2 / H2", "Mô hình v1.0.0 (B_ce) duy trì khả năng tổng quát hóa đến mức nào khi gặp công cụ tổng hợp chưa từng có trong Train/Dev (VieNeu-TTS v3 Turbo)?", "Unseen TTS EER ≤ 15,0% trên tập test_v095_expanded (24.840 dòng)"],
        ],
        col_widths_cm=[2.2, 9.8, 4.0],
    )

    add_heading(doc, 3, "1.2.3 Đối tượng, phạm vi giới hạn, đạo đức sinh trắc học và lộ trình thực hiện")
    add_body(
        doc,
        "Đối tượng nghiên cứu là tín hiệu tiếng nói tiếng Việt được chuẩn hóa về tần số lấy mẫu 16 kHz đơn kênh (mono), độ dài đầu vào mô hình cố định 64.000 mẫu (4,0 giây). Khi đoạn thoại dài hơn 4,0 giây, hệ thống cắt tối đa 5 cửa sổ trượt và gộp điểm trong một lượt suy luận. Về mặt đạo đức và pháp lý (Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP), toàn bộ âm thanh upload hoặc ghi âm được giải mã trực tiếp trên RAM (Zero-Persistence), không lưu tệp âm thanh thô, và nhật ký độ trễ chỉ lưu mã băm SHA-256.",
    )
    add_table(
        doc,
        "Bảng 1.3: Bảng tổng hợp hai chỉ số cốt lõi Trước – Sau của VieTrueVoice v1.0.0",
        ["Chỉ số thành công", "Cách đo chuẩn hóa", "Mốc Trước (Tuần 2)", "Kết quả đạt được (v1.0.0 B_ce)"],
        [
            ["1. Tỷ lệ lỗi phân loại (EER)", "Mốc người nghe dùng tỷ lệ sai; mô hình dùng EER tại ngưỡng khóa trên dev_v095 (−11,5357).", "34,72% lỗi nghe mù (72 lượt, Wilson CI [24,75%; 46,24%])", "Dev: 5,32% · Common disjoint: 7,28% · Unseen VieNeu (24.840): 11,29% (ĐẠT H2 ≤ 15%) · P4 5 SPK: 10,24%"],
            ["2. Thời gian xử lý đoạn thoại", "Đối chiếu thời gian nghe thủ công với thời gian suy luận CPU cục bộ (30 lần liên tiếp).", "5,31 giây (trung vị nghe mù)", "0,4375 giây / 437,5 ms (trung vị CPU Ryzen 5 6600H, P90: 0,5866 s, ĐẠT ≤ 3,0 s)"],
        ],
        col_widths_cm=[3.6, 4.4, 3.6, 4.4],
        font_size=10.5,
        source_note="Nguồn: benchmarks/human_baseline_metrics.csv, out/v095_expanded/eval_ablation_4models.json và out/v095_expanded/latency_B_ce_cpu.csv (24/12/2026).",
    )
    add_table(
        doc,
        "Bảng 1.4: Tiến trình phát triển và cột mốc kỹ thuật tới bản phát hành v1.0.0",
        ["Giai đoạn", "Nội dung kỹ thuật trọng tâm", "Kết quả / Sản phẩm chính"],
        [
            ["W01–W02", "Khởi tạo kiến trúc repo, pipeline CI pytest, khảo sát 5 người dùng và đo mốc nghe mù 72 lượt.", "Thiết lập mốc Trước (34,72% lỗi, 5,31 s)."],
            ["W03–W04", "Thiết kế pipeline lọc 4 cổng, chuẩn hóa âm thanh 16 kHz và mô phỏng kênh nén viễn thông/Zalo.", "Chuẩn hóa 5 kênh codec và cô lập 5 tình nguyện viên P4."],
            ["W05–W06", "Xây dựng kiến trúc SSL-AASIST, FastAPI, Telegram Bot và giao diện WebGL Forensics UI.", "Đạt độ trễ < 3 s, hoàn thiện kiến trúc xử lý in-memory."],
            ["W07–W09", "Hoàn thiện bộ test TDD, triển khai đám mây 0đ (HF Private Hub + Modal Serverless + Vercel).", "Khóa VTV_ENABLE_LIVE_CLONE=false trên bản công khai."],
            ["v1.0.0 (24/12/2026)", "Mở trần 14.932 bản Clean 4/4 (74.660 dòng 5 kênh), Ablation Study 3 cấu hình (B_am, B_ce, A_am), đồng bộ deploy & release GitHub.", "Chốt B_ce: Dev EER 5,32%, Unseen VieNeu 11,29% (đạt H2), P4 10,24%, 416/416 pytest CI xanh."],
        ],
        col_widths_cm=[3.0, 7.2, 5.8],
        font_size=10.0,
    )

    add_heading(doc, 2, "1.3 Cấu trúc đồ án")
    add_body(doc, "Báo cáo gồm 4 chương chính, tài liệu tham khảo và phụ lục:")
    add_bullet(doc, "Chương 1. Tổng quan: ", "Bối cảnh lừa đảo giả giọng tiếng Việt, mốc nghe mù ban đầu, mục tiêu CH1/CH2 và lộ trình phát triển tới phiên bản v1.0.0.")
    add_bullet(doc, "Chương 2. Cơ sở lý thuyết: ", "Tổng hợp tiếng nói Zero-Shot TTS, cơ sở lọc 4 cổng, tiền xử lý tín hiệu, kiến trúc SSL-AASIST, hàm mất mát Dynamic Weighted CE và AM-Softmax, cùng phương pháp đánh giá sinh trắc học.")
    add_bullet(doc, "Chương 3. Kết quả thực nghiệm: ", "Thiết kế hệ thống v1.0.0, xây dựng bộ dữ liệu mở rộng 74.660 dòng 5 kênh, kết quả Ablation Study (B_ce, B_am, A_am), đánh giá theo codec, ma trận nhầm lẫn, độ trễ CPU và triển khai trực tuyến.")
    add_bullet(doc, "Chương 4. Kết luận và kiến nghị: ", "Kết luận theo hai câu hỏi nghiên cứu CH1/CH2, các đóng góp chính, hạn chế hiện tại và hướng phát triển tiếp theo.")


# ---------------------------------------------------------------------------
# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT
# ---------------------------------------------------------------------------
def build_chapter_2(doc: docx.Document) -> None:
    add_heading(doc, 1, "CHƯƠNG 2. CƠ SỞ LÝ THUYẾT")

    add_heading(doc, 2, "2.1 Tổng hợp giọng nói tiếng Việt và bài toán chống giả mạo qua kênh nén")

    add_heading(doc, 3, "2.1.1 Các trường phái tổng hợp giọng nói ít mẫu (Zero-Shot TTS)")
    add_body(
        doc,
        "VieTrueVoice v1.0.0 sử dụng ba công cụ tổng hợp tiếng nói tiếng Việt hiện đại thuộc hai nhóm vai trò rõ rệt: F5-TTS và OmniVoice (Conditional Flow Matching) làm nhóm Seen TTS trong tập huấn luyện, và VieNeu-TTS v3 Turbo làm nhóm Unseen TTS để kiểm định độc lập giả thuyết tổng quát hóa H2.",
    )
    add_body(
        doc,
        "Các mô hình Flow Matching học một trường vận tốc biến đổi nhiễu trắng thành phổ Mel mượt mà theo phương trình vi phân thường, sau đó dùng vocoder neural để tái tạo dạng sóng. Do có khả năng sao chép âm sắc từ đoạn mẫu tham chiếu ngắn, giọng giả sinh ra có độ tự nhiên cao nhưng vẫn tiềm ẩn vi bất thường trong pha và năng lượng ở một số dải tần khi phân tích ở mức khung thời gian.",
    )

    add_heading(doc, 3, "2.1.2 Bài toán chống giả mạo (Anti-Spoofing) và hiện tượng lệch miền nén kênh")
    add_body(
        doc,
        "Bài toán được phát biểu dưới dạng phân loại nhị phân trên tín hiệu âm thanh x ∈ R^T: nhãn 1 đại diện cho giọng thật (bona fide) và nhãn 0 đại diện cho giọng giả (spoof). Trong môi trường viễn thông Việt Nam, tín hiệu x bị đi qua một phép biến đổi kênh nén phi tuyến C_k trước khi đến thiết bị người nhận.",
    )
    add_table(
        doc,
        "Bảng 2.1: Năm cấu hình kênh thoại mô phỏng trong VieTrueVoice v1.0.0",
        ["Mã kênh (codec)", "Đặc điểm kỹ thuật", "Băng thông / Tốc độ bit", "Ứng dụng thực tế"],
        [
            ["clean_16khz", "PCM 16-bit mono gốc không nén", "16 kHz / 256 kbps", "Âm thanh tham chiếu gốc"],
            ["aac_zalo_76k", "AAC-LC mono (Profile A)", "48 kHz / 76 kbps", "Tệp âm thanh đính kèm Zalo"],
            ["opus_zalo_24k", "Opus OGG lai SILK+CELT (Profile B)", "24 kbps", "Tin nhắn thoại (voice note) Zalo"],
            ["g711_alaw", "PCM logarit A-law băng hẹp", "8 kHz / 64 kbps", "Điện thoại cố định PSTN"],
            ["amr_nb", "Adaptive Multi-Rate Narrowband", "8 kHz / 12,2 kbps", "Cuộc gọi di động băng hẹp"],
        ],
        col_widths_cm=[3.2, 4.8, 3.6, 4.4],
        font_size=10.0,
    )

    add_heading(doc, 2, "2.2 Chuẩn bị dữ liệu, kiểm soát chất lượng và chuẩn hóa tín hiệu")

    add_heading(doc, 3, "2.2.1 Nguồn dữ liệu, phân hoạch chống rò rỉ và bộ kiểm định 4 cổng")
    add_body(
        doc,
        "Nguồn giọng thật công khai gồm tập VIVOS (tiếng Việt đọc chuẩn, 65 người nói) và Mozilla Common Voice 8.0 tiếng Việt. Năm tình nguyện viên độc lập (SPK_0003 đến SPK_0007) được cô lập hoàn toàn khỏi quá trình Train, Dev và chọn ngưỡng, chỉ dùng duy nhất làm bộ nghiệm thu P4.",
    )
    add_body(
        doc,
        "Để đảm bảo mẫu giả sinh ra có chất lượng cao và không chứa lỗi phát âm hay biến dạng cơ học, mọi bản clone Clean đều phải đi qua bộ lọc 4 cổng: (G1) độ chính xác nội dung ASR (WER/CER sau chuẩn hóa NFC và dấu thanh cuối từ); (G2) độ tương đồng người nói ECAPA-TDNN so với giọng tham chiếu; (G3) kiểm tra phổ và băng thông; và (G4) tính nhất quán ngữ điệu/cao độ với ngưỡng nhảy cao độ tương đối jump_excess ≤ 0,18 so với clip tham chiếu.",
    )
    add_body(
        doc,
        "Phân hoạch dữ liệu tuân thủ đồng thời ba ràng buộc chống rò rỉ nghiêm ngặt: (1) Speaker-Disjoint giữa Train, Dev và Test; (2) Hard Text-Disjoint theo thứ tự ưu tiên Test → Dev → Train (loại bỏ triệt để mọi câu có cùng văn bản chuẩn hóa); và (3) kiểm tra 0 trùng mã băm SHA-256 trên phiên bản clean_16khz giữa mọi cặp split.",
    )

    add_heading(doc, 3, "2.2.2 Đường ống tiền xử lý tín hiệu, nối lặp và tăng cường dữ liệu")
    add_body(
        doc,
        "Mọi tệp âm thanh đầu vào (WAV, M4A, AAC, MP3, OPUS, AMR, FLAC, WebM) được nhận diện bằng magic bytes và giải mã trực tiếp trên bộ nhớ RAM qua FFmpeg stream về định dạng 16 kHz đơn kênh (mono). Độ dài tensor đầu vào của mô hình được cố định chính xác L = 64.000 mẫu (4,0 giây). Khi đoạn âm thanh ngắn hơn 64.000 mẫu, hệ thống sử dụng kỹ thuật nối lặp tuần hoàn (Repeat Padding) thay cho đệm số 0 (Zero-padding) nhằm duy trì tính liên tục phổ–thời gian cho bộ lọc đồ thị AASIST.",
    )
    add_equation(
        doc,
        omml_sub(omml_r("x"), omml_r("pad"))
        + omml_r(" = ")
        + omml_r("Repeat", normal=True)
        + omml_delim(omml_r("x"), "(", ")")
        + omml_sub(omml_r("[0 : L]"), omml_r("L=64.000")),
        "2.1",
        note="Công thức nối lặp tuần hoàn bảo toàn tính liên tục phổ – thời gian.",
    )
    add_body(
        doc,
        "Trong lúc huấn luyện, kỹ thuật tăng cường dữ liệu RawBoost được áp dụng trực tiếp trên sóng âm miền thời gian để mô phỏng nhiễu cộng, nhiễu xung và méo phi tuyến đường truyền, giúp tăng tính bền vững khi suy luận ngoài thực tế.",
    )

    add_heading(doc, 2, "2.3 Biểu diễn âm thanh và kiến trúc mạng SSL-AASIST")

    add_heading(doc, 3, "2.3.1 So sánh đặc trưng phổ thủ công (LFCC + GMM) và học tự giám sát wav2vec 2.0")
    add_body(
        doc,
        "Đặc trưng phổ tuyến tính (LFCC) kết hợp mô hình hỗn hợp Gauss (GMM) dễ bị suy giảm khi nén băng hẹp do chỉ dựa trên thông tin phổ cục bộ cố định. Ngược lại, bộ mã hóa tự giám sát wav2vec 2.0 tiếng Việt (nguyenvulebinh/wav2vec2-base-vietnamese-250h) học được biểu diễn ngữ âm và đặc trưng thanh quản phong phú trực tiếp từ sóng âm thô 16 kHz mà không phụ thuộc vào nhãn giả mạo.",
    )

    add_heading(doc, 3, "2.3.2 Đường truyền xuôi và mạng đồ thị chú ý không đồng nhất AASIST")
    add_body(
        doc,
        "Mô hình SSL-AASIST của VieTrueVoice v1.0.0 ghép nối trực tiếp backbone wav2vec 2.0 (12 tầng Transformer) với khối đồ thị chú ý không đồng nhất AASIST [4]. Khối AASIST xây dựng đồng thời đồ thị phổ và đồ thị thời gian, áp dụng cơ chế chú ý xếp chồng không đồng nhất (HS-GAL) để phát hiện các vi bất thường cục bộ ở cả chiều tần số lẫn chiều thời gian. Tổng số tham số của mô hình là 94.830.662 (trong đó pha 1 chỉ huấn luyện 458.950 tham số đầu phân loại, pha 2 mở khóa toàn bộ 94.830.662 tham số).",
    )

    add_heading(doc, 2, "2.4 Hàm mục tiêu, chiến lược huấn luyện và hiệu chuẩn suy luận")

    add_heading(doc, 3, "2.4.1 Hàm mất mát Dynamic Weighted Cross-Entropy và AM-Softmax")
    add_body(
        doc,
        "Để xử lý mất cân bằng lớp một cách minh bạch và không gây bù trừ kép (double penalty), hệ thống tính động trọng số lớp theo tỷ lệ nghịch tần suất thực tế của tập huấn luyện và tuyệt đối không dùng chung WeightedRandomSampler:",
    )
    add_equation(
        doc,
        omml_sub(omml_r("w"), omml_r("c"))
        + omml_r(" = ")
        + omml_frac(omml_r("N"), omml_r("2 · ") + omml_sub(omml_r("N"), omml_r("c"))),
        "2.2",
        note="Với tập Train Method B (52.135 spoof, 46.783 bona fide): w = [0,472947; 0,527053].",
    )
    add_body(
        doc,
        "Trong Ablation Study của v1.0.0, hàm Dynamic Weighted Cross-Entropy (cấu hình B_ce) được đối chứng trực tiếp với AM-Softmax (biên góc m = 0,35, hệ số phóng đại s = 30,0 trên cấu hình B_am và A_am). Quá trình huấn luyện tuân theo chiến lược 2 pha nhằm chống quên thảm khốc: Pha 1 (2 epoch, đóng băng SSL, lr = 1e-4) để ổn định đầu phân loại AASIST; Pha 2 (tối đa 5 epoch, early stopping patience = 2, mở khóa toàn mạng với lr_head = 1e-5 và lr_ssl = 1e-6) cùng AMP FP16.",
    )

    add_heading(doc, 3, "2.4.2 Suy luận đa cửa sổ Consensus Asymmetric Veto và hiệu chuẩn độ tin cậy")
    add_body(
        doc,
        "Khi suy luận đoạn âm thanh dài hơn 4,0 giây, hệ thống trích xuất tối đa 5 cửa sổ trượt (độ dài 64.000 mẫu, bước trượt 16.000 mẫu = 1,0 giây), gộp thành một mini-batch và chạy trong một lượt truyền xuôi duy nhất. Sau đó, điểm logit thô s được so với ngưỡng vận hành θ (−11,5357 đã khóa trên tập dev_v095): s ≥ θ kết luận giọng thật (nhãn 1), s < θ kết luận giọng giả (nhãn 0). Vùng |s − θ| ≤ 8,0 được gắn cờ cảnh báo BORDERLINE.",
    )

    add_heading(doc, 2, "2.5 Phương pháp đánh giá khoa học và nền tảng triển khai")

    add_heading(doc, 3, "2.5.1 Các độ đo sinh trắc học và kiểm định thống kê")
    add_body(
        doc,
        "Do phân bố lớp thật/giả có thể lệch mạnh trong thực tế, đồ án không dùng Accuracy làm chỉ số chính mà dùng Equal Error Rate (EER), ROC-AUC, Macro F1, FPR (APCER) và FNR (BPCER):",
    )
    add_equation(
        doc,
        omml_r("EER = ")
        + omml_r("FPR", normal=True)
        + omml_delim(omml_sup(omml_r("θ"), omml_r("*")), "(", ")")
        + omml_r(" = ")
        + omml_r("FNR", normal=True)
        + omml_delim(omml_sup(omml_r("θ"), omml_r("*")), "(", ")"),
        "2.3",
        note="Điểm cân bằng nơi tỷ lệ bỏ sót giọng giả bằng tỷ lệ báo nhầm giọng thật.",
    )

    add_heading(doc, 3, "2.5.2 Ngăn xếp công nghệ, bảo mật sinh trắc học và kiến thức AWS Academy")
    add_body(
        doc,
        "Hệ thống sử dụng Python 3.12, PyTorch 2.6 (CUDA/CPU), Transformers, FFmpeg, FastAPI, Brutalist WebGL Forensics UI (Three.js, GSAP, Canvas), Python-Telegram-Bot và pytest. Hạ tầng triển khai công khai 0đ kết hợp Private Hugging Face Model Hub (lưu trọng số v1.0.0 B_ce và 5 mẫu demo VIVOS), Modal Serverless (2 vCPU, 3.072 MB RAM, volume cache tự kiểm tra SHA-256) và Vercel (giao diện tĩnh). Nội dung thiết kế đám mây và bảo mật được đối chiếu với 3 chứng chỉ AWS Academy Gói A hoàn tất (minh chứng ở Phụ lục 3).",
    )


# ---------------------------------------------------------------------------
# CHƯƠNG 3. KẾT QUẢ THỰC NGHIỆM
# ---------------------------------------------------------------------------
def build_chapter_3(doc: docx.Document) -> None:
    add_heading(doc, 1, "CHƯƠNG 3. KẾT QUẢ THỰC NGHIỆM")

    add_heading(doc, 2, "3.1 Thiết kế kiến trúc hệ thống và bộ dữ liệu mở rộng v1.0.0")

    add_heading(doc, 3, "3.1.1 Kiến trúc dịch vụ và chế độ triển khai công khai")
    add_body(
        doc,
        "Phiên bản VieTrueVoice v1.0.0 phân tách rõ ba tầng độc lập: (1) tầng giao diện người dùng (Vercel phục vụ WebGL Forensics UI tĩnh chỉ hiện CASE 01–02 và Tab Kiểm định); (2) tầng suy luận trực tuyến (Modal Serverless chạy FastAPI và Telegram Webhook dùng chung duy nhất một thực thể mô hình B_ce trong bộ nhớ, khóa cứng VTV_ENABLE_LIVE_CLONE=false); và (3) tầng lưu trữ trọng số riêng tư (Private HF Model Hub taihugging/vietruevoice-v1.0.0).",
    )

    add_heading(doc, 3, "3.1.2 Mở rộng dữ liệu đạt 4/4 cổng và cấu trúc manifest v1.0.0")
    add_body(
        doc,
        "Quá trình mở rộng không giới hạn (uncapped) sinh và lọc đạt 4/4 cổng thu được tổng cộng 14.932 bản clone Clean độc bản (0 lỗi runtime): 6.630 bản F5-TTS, 6.081 bản OmniVoice CFM và 2.221 bản VieNeu-TTS v3 Turbo. Sau khi nén đồng bộ qua 5 kênh codec, kho dữ liệu mở rộng đạt 74.660 dòng âm thanh (0 lỗi nén). Từ kho này, đồ án dựng bộ manifest chuẩn v1.0.0 và kiểm toán toàn diện 148.699/148.699 đường dẫn tệp đọc được (BAD=0), 0 trùng mã băm SHA-256 clean_16khz giữa mọi cặp split.",
    )
    add_table(
        doc,
        "Bảng 3.1: Cấu trúc bộ manifest VieTrueVoice v1.0.0 (5 kênh codec, 0% rò rỉ)",
        ["Tập manifest", "Tổng dòng", "Thật / Giả", "Thời lượng", "Người nói", "Max spoof speaker"],
        [
            ["train_v095_B_capped (v1.0.0)", "98.918", "46.783 / 52.135", "116,68 giờ", "113", "CV_21f3ee0b… (5,75%)"],
            ["train_v095_A_uncapped (Ablation)", "110.233", "46.783 / 63.450", "130,45 giờ", "113", "CV_21f3ee0b… (22,56%)"],
            ["dev_v095 (khóa ngưỡng)", "11.401", "10.461 / 940", "12,59 giờ", "15", "CV_b145cdf4… (7,98%)"],
            ["test_v095_expanded (Unseen VieNeu)", "24.840", "13.735 / 11.105", "23,45 giờ", "19", "VIVOSSPK17 (10,99%)"],
            ["test_v095_common_disjoint", "24.471", "13.576 / 10.895", "23,07 giờ", "19", "VIVOSSPK17 (11,01%)"],
            ["test_v094_common_disjoint", "15.801", "13.576 / 2.225", "15,60 giờ", "15", "VIVOSDEV08 (6,74%)"],
        ],
        col_widths_cm=[4.8, 2.0, 2.9, 2.1, 1.6, 2.6],
        font_size=9.5,
        source_note="Nguồn: outputs_local/manifests/v095/integrity_report.json (24/12/2026). Lọc Hard Text-Disjoint loại 49 dòng Dev, 217 dòng bona Train và 105 dòng spoof Train.",
    )

    add_heading(doc, 2, "3.2 Kiểm thử phần mềm tự động (TDD / CI) và độ trễ suy luận")

    add_heading(doc, 3, "3.2.1 Bộ kiểm thử tự động pytest và GitHub Actions CI")
    add_body(
        doc,
        "Toàn bộ các khối chức năng lõi gồm tiền xử lý âm thanh, nối lặp Repeat Padding, bộ nạp Magic Bytes, phân hoạch chống rò rỉ, hàm mất mát Dynamic Weighted CE / AM-Softmax, suy luận đa cửa sổ, API FastAPI, Bot Telegram và cấu hình deploy Modal/HF/Vercel đều được bảo vệ bằng bộ kiểm thử tự động pytest. Trên nhánh main phát hành v1.0.0, toàn bộ 416/416 bài kiểm thử đều đạt (0 lỗi, thời gian chạy cục bộ 67,35 giây; GitHub Actions CI báo Success 100%).",
    )

    add_heading(doc, 3, "3.2.2 Đo độ trễ suy luận CPU thực tế của VieTrueVoice v1.0.0 (B_ce)")
    add_body(
        doc,
        "Đồ án đo lặp liên tiếp 30 lần trên CPU cục bộ (AMD Ryzen 5 6600H, 6 lõi / 12 luồng) với mẫu âm thanh dài 5,47 giây (sample_spoof_f5tts.wav, suy luận đa cửa sổ) và checkpoint chính thức out/v095_expanded/B_ce/best_model.pt.",
    )
    add_table(
        doc,
        "Bảng 3.2: Kết quả đo độ trễ suy luận CPU (30 lần liên tiếp) của v1.0.0 (B_ce)",
        ["Chỉ số độ trễ", "Giá trị đo (giây)", "Giá trị đo (ms)", "Mục tiêu NFR / Đánh giá"],
        [
            ["Trung vị (Median)", "0,4375 s", "437,5 ms", "≤ 3,0 s → ĐẠT"],
            ["Trung bình (Mean)", "0,4728 s", "472,8 ms", "Ổn định, dao động thấp"],
            ["Phân vị 90 (P90)", "0,5866 s", "586,6 ms", "Nhanh hơn 5 lần so với trần"],
            ["Nhanh nhất / Chậm nhất", "0,4221 s / 0,6062 s", "422,1 / 606,2 ms", "Không có đột biến độ trễ"],
        ],
        col_widths_cm=[4.2, 3.6, 3.6, 4.6],
        source_note="Nguồn: out/v095_expanded/latency_B_ce_cpu.csv (24/12/2026).",
    )

    add_heading(doc, 2, "3.3 Kết quả huấn luyện và Ablation Study của VieTrueVoice v1.0.0")

    add_heading(doc, 3, "3.3.1 Quá trình huấn luyện 2 pha của ba cấu hình v1.0.0 (B_ce, B_am, A_am)")
    add_body(
        doc,
        "Ba cấu hình được huấn luyện trên cùng điều kiện phần cứng RTX 3050 4 GB (batch_size=8, accum_steps=2, effective_batch=16, AMP=True, peak VRAM Pha 1: 1.393,3 MB, Pha 2: 2.284,7 MB). Trọng số lớp tính động từ manifest thực tế: Method B w = [0,472947; 0,527053] và Method A w = [0,424401; 0,575599]. B_ce đạt Dev EER tốt nhất tại epoch 5 (5,32%), trong khi B_am đạt 5,97% (đánh giá lại 6,00%) và A_am đạt 5,64%.",
    )
    add_figure(
        doc,
        ASSETS / "v1_training_curves.png",
        "Hình 3.1: Diễn biến Train Loss và Dev EER (%) theo epoch của ba cấu hình v1.0.0 (Pha 1: ep 1–2, Pha 2: ep 3–7)",
        max_width_cm=15.0,
    )

    add_heading(doc, 3, "3.3.2 Kết quả đối chứng Ablation Study (ngưỡng khóa chặt trên dev_v095)")
    add_table(
        doc,
        "Bảng 3.3: Kết quả đánh giá ba cấu hình VieTrueVoice v1.0.0 (ngưỡng khóa duy nhất trên dev_v095.csv)",
        ["Cấu hình", "Ngưỡng Dev", "Dev EER", "Unseen VieNeu (24.840)", "Common Disjoint (24.471)", "Common Seen+Unseen (15.801)", "P4 5 SPK (1.545)"],
        [
            ["B_ce (★ v1.0.0)", "−11,5357", "5,32%", "11,29% / AUC 0,9532 / F1 0,8657", "11,35%", "7,28%", "10,24% / AUC 0,9574"],
            ["B_am (AM-Softmax)", "−22,2404", "6,00%", "13,18% / AUC 0,9410 / F1 0,8560", "13,21%", "8,63%", "11,78% / AUC 0,9557"],
            ["A_am (Uncapped)", "−15,8217", "5,64%", "17,65% / AUC 0,9046 / F1 0,7932", "17,66%", "10,70%", "12,66% / AUC 0,9502"],
        ],
        col_widths_cm=[2.6, 1.8, 1.4, 3.6, 2.2, 2.2, 2.2],
        font_size=9.0,
        source_note="Nguồn: out/v095_expanded/eval_ablation_4models.json (24/12/2026).",
    )
    add_body(
        doc,
        "Hai kết luận cốt lõi rút ra từ Bảng 3.3: (1) giới hạn người nói chiếm ưu thế CV_21f3ee0b392a8c90 ở mức 300 Clean/TTS (B_am so với A_am) giúp giảm mạnh EER Unseen VieNeu 4,47 điểm phần trăm (17,65% → 13,18%); và (2) trên cùng tập dữ liệu cân bằng Method B, hàm mất mát Dynamic Weighted CE (B_ce) vượt trội hoàn toàn so với AM-Softmax (B_am) trên mọi tập đánh giá (11,29% vs 13,18% trên Unseen VieNeu; 5,32% vs 6,00% trên Dev; 7,28% vs 8,63% trên Common; 10,24% vs 11,78% trên P4).",
    )

    add_heading(doc, 2, "3.4 Phân tích chi tiết v1.0.0 (B_ce) theo kênh nén, ma trận nhầm lẫn và người nói")

    add_heading(doc, 3, "3.4.1 Phân tích EER theo từng kênh codec")
    add_table(
        doc,
        "Bảng 3.4: EER (%) của VieTrueVoice v1.0.0 (B_ce) theo năm kênh truyền codec",
        ["Tập đánh giá", "Clean 16k", "Zalo AAC 76k", "Zalo Opus 24k", "G.711 A-law", "AMR-NB 8k", "Worst codec"],
        [
            ["dev_v095 (11.401)", "5,85%", "5,63%", "4,79%", "4,79%", "5,37%", "Clean (5,85%)"],
            ["test_v094_common_disjoint (15.801)", "7,64%", "7,19%", "6,97%", "6,74%", "7,11%", "Clean (7,64%)"],
            ["test_v095_expanded (24.840)", "12,91%", "13,81%", "12,53%", "13,56%", "1,60%", "AAC (13,81%)"],
            ["p4_all_1545 (5 SPK)", "10,71%", "10,71%", "10,22%", "7,14%", "15,48%", "AMR-NB (15,48%)"],
        ],
        col_widths_cm=[4.4, 1.8, 2.0, 2.0, 1.9, 1.8, 2.1],
        font_size=9.5,
        source_note="Nguồn: out/v095_expanded/eval_ablation_4models.json (24/12/2026).",
    )
    add_figure(
        doc,
        ASSETS / "v1_codec_eer.png",
        "Hình 3.2: Biểu đồ so sánh EER (%) của VieTrueVoice v1.0.0 (B_ce) theo từng kênh codec",
        max_width_cm=14.8,
    )

    add_heading(doc, 3, "3.4.2 Ma trận nhầm lẫn và kết quả trên 5 tình nguyện viên P4")
    add_figure(
        doc,
        ASSETS / "v1_confusion_matrices.png",
        "Hình 3.3: Ma trận nhầm lẫn (0=Giả, 1=Thật) của B_ce tại ngưỡng Dev θ = −11,5357 trên Dev, Unseen VieNeu và P4",
        max_width_cm=15.0,
    )
    add_table(
        doc,
        "Bảng 3.5: Kết quả chi tiết của B_ce trên năm tình nguyện viên nghiệm thu độc lập P4 (1.545 tệp)",
        ["Người nói", "Số tệp (gộp)", "Acc gộp", "EER gộp", "Acc VieNeu (Unseen)", "EER VieNeu"],
        [
            ["SPK_0003", "325", "95,08%", "8,00%", "90,86%", "9,00%"],
            ["SPK_0004", "295", "92,54%", "4,29%", "88,97%", "8,00%"],
            ["SPK_0005", "325", "89,85%", "6,67%", "87,43%", "9,00%"],
            ["SPK_0006", "275", "90,18%", "0,00%", "80,00%", "0,00%"],
            ["SPK_0007", "325", "83,38%", "20,89%", "80,00%", "21,33%"],
        ],
        col_widths_cm=[2.6, 2.4, 2.4, 2.4, 3.2, 3.0],
        font_size=10.0,
        source_note="Nguồn: out/v095_expanded/eval_ablation_4models.json (p4_all_1545 và p4_unseen_vieneu_795).",
    )

    add_heading(doc, 3, "3.4.3 Kiểm chứng triển khai trực tuyến v1.0.0 (Modal + HF Hub + Vercel)")
    add_body(
        doc,
        "Trọng số chính thức B_ce (SHA-256: 1768bc6b73e7da03ad5af8cc45ee87ee1d29ccb1d29a742b8c4e74d7f439df1e) đã được tải lên kho riêng tư Hugging Face Hub (taihugging/vietruevoice-v1.0.0) cùng 5 mẫu demo công khai VIVOS. Backend Modal Serverless (https://saketai72--vietruevoice-api-fastapi-app.modal.run) trả về HTTP 200 OK tại /health với version='1.0.0', threshold=-11.535655, live_clone_enabled=false và telegram_bot_enabled=true. Giao diện tĩnh trên Vercel (https://vie-true-voice-two.vercel.app/) kết nối trực tiếp tới backend này. Kết quả chấm trực tuyến 5 mẫu demo khớp hoàn toàn với kết quả cục bộ (mẫu thật: +15,5795, nhãn 1; 4 mẫu giả: −11,7355 đến −14,2837, nhãn 0).",
    )


# ---------------------------------------------------------------------------
# CHƯƠNG 4. KẾT LUẬN VÀ KIẾN NGHỊ
# ---------------------------------------------------------------------------
def build_chapter_4(doc: docx.Document) -> None:
    add_heading(doc, 1, "CHƯƠNG 4. KẾT LUẬN VÀ KIẾN NGHỊ")

    add_heading(doc, 2, "4.1 Kết luận theo các câu hỏi nghiên cứu")
    add_bullet(
        doc,
        "CH1 / H1 (Độ bền nén kênh thoại — ĐẠT): ",
        "Trên tập dev_v095 (11.401 tệp), mô hình v1.0.0 (B_ce) đạt EER 5,32% (AUC 0,9871, tất cả 5 kênh đều ≤ 5,85%). Trên tập common disjoint (15.801 tệp), EER đạt 7,28% (tất cả 5 kênh đều ≤ 7,64%), đạt vững mục tiêu ≤ 8,0%.",
    )
    add_bullet(
        doc,
        "CH2 / H2 (Tổng quát hóa công cụ TTS chưa gặp — ĐẠT): ",
        "Trên tập mở rộng Unseen VieNeu-TTS v3 Turbo (24.840 tệp, 0% rò rỉ), B_ce đạt EER 11,29% (AUC 0,9532, Macro F1 0,8657, FNR 3,76%), kênh kém nhất (Zalo AAC 76 kbps) đạt 13,81%, vượt xa yêu cầu ≤ 15,0%. Trên 5 tình nguyện viên nghiệm thu độc lập P4 (1.545 tệp), B_ce đạt EER 10,24% (AUC 0,9574, Macro F1 0,8809).",
    )

    add_heading(doc, 2, "4.2 Các đóng góp chính của đồ án")
    add_bullet(doc, "Đóng góp 1 — Kho dữ liệu mở rộng 4/4 cổng không rò rỉ: ", "Sinh và kiểm định 14.932 bản Clean 4/4 từ 3 bộ sinh TTS tiếng Việt (74.660 dòng qua 5 kênh codec), kiểm toán 148.699/148.699 tệp hợp lệ và 0 trùng SHA-256 giữa mọi cặp split.")
    add_bullet(doc, "Đóng góp 2 — Kết quả Ablation Study minh bạch và mô hình v1.0.0 (B_ce): ", "Chứng minh thực nghiệm hiệu quả của việc cân bằng speaker (Method B cap 300/TTS) và Dynamic Weighted Cross-Entropy vượt trội hơn AM-Softmax trên mọi tập đo.")
    add_bullet(doc, "Đóng góp 3 — Hệ thống triển khai 0đ tuân thủ pháp lý: ", "Đóng gói trọn bộ FastAPI, WebGL Forensics UI (Vercel), Modal Serverless (ngưỡng khóa Dev −11,5357), Telegram Bot, 416/416 pytest CI xanh và xử lý hoàn toàn trên RAM.")

    add_heading(doc, 2, "4.3 Hạn chế hiện tại và mối đe dọa độ giá trị")
    add_bullet(doc, "Tỷ lệ báo nhầm (FPR/APCER) trên Unseen TTS tại ngưỡng Dev: ", "Tại ngưỡng khóa trên Dev (−11,5357), FPR trên test_v095_expanded là 24,27% (đánh đổi với FNR rất thấp 3,76%). Khi áp dụng cho môi trường khác cần cân chỉnh lại ngưỡng theo chi phí rủi ro.")
    add_bullet(doc, "Độ lệch theo người nói cá biệt (SPK_0007): ", "Trong bộ P4, SPK_0007 (giọng trầm) vẫn có EER 20,89% cao hơn đáng kể so với 4 người nói còn lại (0,00%–8,00%).")
    add_bullet(doc, "Hiệu chuẩn xác suất Temperature Scaling: ", "Hệ số nhiệt độ T = 6,0 trong tầng ứng dụng chưa được fit lại riêng trên phân bố logit của B_ce.")

    add_heading(doc, 2, "4.4 Kiến nghị và hướng phát triển")
    add_bullet(doc, "Fit lại hiệu chuẩn xác suất và ngưỡng đa mức: ", "Tính lại T_calib tối ưu Balanced-NLL riêng cho B_ce và thiết kế ngưỡng linh hoạt theo mức độ nhạy của từng ứng dụng (ngân hàng vs cảnh báo cá nhân).")
    add_bullet(doc, "Mở rộng thêm bộ sinh TTS và dữ liệu thực địa: ", "Bổ sung các bộ sinh tiếng Việt mới nhất và dữ liệu cuộc gọi VoIP thực tế (có nhiễu nền và vang phòng) từ nguồn được phép công khai.")


# ---------------------------------------------------------------------------
# TÀI LIỆU THAM KHẢO
# ---------------------------------------------------------------------------
def build_references(doc: docx.Document) -> None:
    add_heading(doc, 1, "TÀI LIỆU THAM KHẢO")
    refs = [
        "[1] Tak, H., Todisco, M., Wang, X., Jung, J. W., Yamagishi, J., & Evans, N. (2022). Automatic Speaker Verification Spoofing and Deepfake Detection Using Wav2vec 2.0 and Data Augmentation. Proc. Speaker Odyssey 2022, 112–119.",
        "[2] Tak, H., Kamble, M., Patino, J., Todisco, M., & Evans, N. (2022). RawBoost: A Raw Data Boosting and Augmentation Method applied to Automatic Speaker Verification Anti-Spoofing. Proc. IEEE ICASSP 2022, 6382–6386.",
        "[3] Baevski, A., Zhou, Y., Mohamed, A., & Auli, M. (2020). wav2vec 2.0: A Framework for Self-Supervised Learning of Speech Representations. NeurIPS 2020, 12449–12460.",
        "[4] Jung, J. W., Heo, H. S., Tak, H., Shim, H. J., Chung, J. S., Lee, B. J., Yu, H. J., & Evans, N. (2022). AASIST: Audio Anti-Spoofing Using Integrated Spectro-Temporal Graph Attention Networks. Proc. IEEE ICASSP 2022, 6367–6371.",
        "[5] Chen, Y., Niu, Z., Ma, Z., Deng, K., Wang, C., Zhao, J., Yu, K., & Chen, X. (2024). F5-TTS: A Fairytaler that Fakes Fluent and Faithful Speech with Flow Matching. arXiv:2410.06885.",
        "[6] Luong, H. T., & Vu, H. Q. (2016). A non-expert Kaldi recipe for Vietnamese Speech Recognition System (VIVOS Corpus). WLSI-3 / O-COCOSDA 2016.",
        "[7] Ardila, R., et al. (2020). Common Voice: A Massively-Multilingual Speech Corpus. LREC 2020, 4218–4222.",
        "[8] Nguyen, V. L. B. (2021). Vietnamese wav2vec 2.0 Base Model (wav2vec2-base-vietnamese-250h). Hugging Face Hub.",
        "[9] Wang, H., Wang, Y., Zhou, Z., Ji, X., Gong, D., Zhou, J., Li, Z., & Liu, W. (2018). CosFace: Large Margin Cosine Loss for Deep Face Recognition (AM-Softmax). CVPR 2018.",
        "[10] Desplanques, B., Thienpondt, J., & Demuynck, K. (2020). ECAPA-TDNN: Emphasized Channel Attention, Propagation and Aggregation in TDNN Based Speaker Verification. Interspeech 2020.",
        "[11] Quốc hội nước CHXHCN Việt Nam (2025). Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 và Nghị định hướng dẫn số 356/2025/NĐ-CP.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.8)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.35
        run = p.add_run(r)
        set_run_font(run, size=12)


# ---------------------------------------------------------------------------
# PHỤ LỤC
# ---------------------------------------------------------------------------
def build_appendices(doc: docx.Document) -> None:
    add_heading(doc, 1, "PHỤ LỤC")

    add_heading(doc, 2, "Phụ lục 1. Hồ sơ trọng số phát hành VieTrueVoice v1.0.0 (B_ce)")
    add_table(
        doc,
        "Bảng PL1.1: Thông tin định danh và siêu tham số huấn luyện của VieTrueVoice v1.0.0 (B_ce)",
        ["Thuộc tính", "Giá trị xác thực"],
        [
            ["Đường dẫn cục bộ & kích thước", "out/v095_expanded/B_ce/best_model.pt · 379.445.413 byte"],
            ["Mã băm SHA-256", "1768bc6b73e7da03ad5af8cc45ee87ee1d29ccb1d29a742b8c4e74d7f439df1e"],
            ["Kho lưu trữ riêng tư HF Hub", "https://huggingface.co/taihugging/vietruevoice-v1.0.0 (private)"],
            ["Backend Modal Serverless", "https://saketai72--vietruevoice-api-fastapi-app.modal.run (θ = −11,535655)"],
            ["Frontend Vercel", "https://vie-true-voice-two.vercel.app/"],
            ["Siêu tham số huấn luyện", "Dynamic Weighted CE w = [0,472947; 0,527053] · bs=8, accum=2, AMP=True · P1: 2 ep (lr=1e-4), P2: 5 ep (lr_head=1e-5, lr_ssl=1e-6)"],
            ["Kết quả tốt nhất", "Epoch 5 (P2) · Dev EER = 5,32% · Unseen VieNeu EER = 11,29% · P4 EER = 10,24%"],
            ["Kiểm thử & mã nguồn", "416/416 pytest xanh (GitHub Actions CI Success) · nhánh main @ tag v1.0.0"],
        ],
        col_widths_cm=[4.8, 11.2],
        font_size=10.0,
        source_note="Nguồn: out/v095_expanded/B_ce/run_summary.json và out/v095_expanded/eval_ablation_4models.json (24/12/2026).",
    )

    add_heading(doc, 2, "Phụ lục 2. Lịch sử huấn luyện 7 epoch của B_ce")
    add_table(
        doc,
        "Bảng PL2.1: Lịch sử huấn luyện chi tiết theo từng epoch của VieTrueVoice v1.0.0 (B_ce)",
        ["Pha", "Epoch", "Train Loss", "Dev EER", "Dev Thr", "Peak VRAM", "Thời gian"],
        [
            ["Pha 1", "1", "0,056400", "7,44%", "−4,2353", "1.393,3 MB", "1.305,4 s"],
            ["Pha 1", "2", "0,042181", "7,34%", "−3,5923", "1.393,3 MB", "1.302,4 s"],
            ["Pha 2", "3", "0,029023", "7,07%", "−7,8232", "2.281,8 MB", "4.203,7 s"],
            ["Pha 2", "4", "0,013493", "7,23%", "−10,6539", "2.284,7 MB", "4.427,0 s"],
            ["Pha 2", "5 (★ Best)", "0,009446", "5,32%", "−11,5377", "2.284,7 MB", "4.377,0 s"],
            ["Pha 2", "6", "0,006896", "6,17%", "−11,4340", "2.284,7 MB", "4.430,6 s"],
            ["Pha 2", "7", "0,005052", "6,28%", "−11,1445", "2.284,7 MB", "4.226,3 s"],
        ],
        col_widths_cm=[1.8, 2.2, 2.4, 2.0, 2.2, 2.8, 2.6],
        font_size=10.0,
        source_note="Nguồn: out/v095_expanded/B_ce/run_summary.json (tổng thời gian: 404,59 phút trên RTX 3050 4 GB).",
    )

    add_heading(doc, 2, "Phụ lục 3. Khai báo sử dụng AI và minh chứng 3 chứng chỉ AWS Academy Gói A")
    add_body(
        doc,
        "Trong suốt quá trình thực hiện đồ án và hoàn thiện phiên bản v1.0.0, các công cụ AI (Antigravity Agent, Claude, Gemini) chỉ đóng vai trò hỗ trợ tra cứu tài liệu, sinh khung kiểm thử TDD, dàn trang giao diện và định dạng báo cáo. Mọi giả thuyết khoa học, quy tắc chống rò rỉ, quyết định lựa chọn B_ce từ Ablation Study và 416/416 bài kiểm thử tự động đều do sinh viên trực tiếp thực nghiệm, kiểm chứng và chịu trách nhiệm.",
    )
    if CERT_DIR.is_dir():
        for img in sorted(CERT_DIR.iterdir()):
            if img.suffix.lower() in {".png", ".jpg", ".jpeg"}:
                add_figure(doc, img, f"Hình PL3: Minh chứng chứng chỉ AWS Academy ({img.stem})", max_width_cm=13.5)


def build_document() -> pathlib.Path:
    doc = docx.Document()
    setup_styles(doc)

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
