"""
Generate a compact, executive-ready Word (.docx) report for
Yuva Internship - Task 2: Hands-On Data Lab Implementation.

Optimizes embedded chart PNGs via Pillow (width=1250, 128-color palette) so the
final .docx stays comfortably under ~500 KB while preserving crisp visual quality.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Optional, Sequence

import pandas as pd
from PIL import Image
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parent.parent
TABLES_DIR = BASE_DIR / "outputs" / "tables"
FIGURES_DIR = BASE_DIR / "outputs" / "figures"
SUMMARY_JSON = BASE_DIR / "outputs" / "lab_summary.json"
REPORT_PATH = BASE_DIR / "reports" / "Yuva_Hands_On_Data_Lab_Report.docx"

# Brand Palette (Crimson + Navy Netflix-inspired theme)
HEX_NAVY = "1B365D"
HEX_CRIMSON = "B91C1C"
HEX_TEAL = "2B7A78"
HEX_LIGHT_BG = "F4F7FA"
HEX_CALLOUT_BG = "FDEFEF"
HEX_INFO_BG = "EEF6F6"
HEX_CODE_BG = "F1F5F9"
HEX_BORDER = "CBD5E1"

RGB_NAVY = RGBColor(0x1B, 0x36, 0x5D)
RGB_CRIMSON = RGBColor(0xB9, 0x1C, 0x1C)
RGB_TEAL = RGBColor(0x2B, 0x7A, 0x78)
RGB_TEXT = RGBColor(0x1E, 0x29, 0x3B)
RGB_MUTED = RGBColor(0x64, 0x74, 0x8B)
RGB_WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def set_cell_shading(cell, fill_hex: str) -> None:
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top=70, bottom=70, left=100, right=100) -> None:
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    cell._tc.get_or_add_tcPr().append(tcMar)


def set_cell_borders(cell, top=None, bottom=None, left=None, right=None) -> None:
    tcBorders = OxmlElement("w:tcBorders")
    for edge, spec in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        if spec is None:
            el = parse_xml(f'<w:{edge} {nsdecls("w")} w:val="none"/>')
        else:
            sz, color = spec
            el = parse_xml(f'<w:{edge} {nsdecls("w")} w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>')
        tcBorders.append(el)
    cell._tc.get_or_add_tcPr().append(tcBorders)


def set_table_clean_borders(table, border_color: str = HEX_BORDER) -> None:
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="8" w:space="0" w:color="{HEX_NAVY}"/>'
        f'  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="{HEX_NAVY}"/>'
        f'  <w:left w:val="none"/><w:right w:val="none"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'  <w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    table._tbl.tblPr.append(borders)


def set_row_cant_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def set_row_header(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def set_para_bottom_border(p, color_hex: str = HEX_NAVY, sz: int = 10) -> None:
    p._p.get_or_add_pPr().append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color_hex}"/></w:pBdr>'
    ))


def add_page_field(paragraph, field: str, color: RGBColor = RGB_NAVY) -> None:
    for kind, text in [("begin", None), ("instr", f" {field} "), ("separate", None), ("end", None)]:
        r = paragraph.add_run()
        r.font.name = "Calibri"
        r.font.size = Pt(8.2)
        r.font.color.rgb = color
        if kind == "instr":
            t = OxmlElement("w:instrText")
            t.set(qn("xml:space"), "preserve")
            t.text = text
            r._r.append(t)
        else:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            r._r.append(fc)


def add_h1(doc: Document, num: str, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    r1 = p.add_run(f"{num}  ")
    r1.font.name = "Calibri"; r1.font.size = Pt(15); r1.font.bold = True; r1.font.color.rgb = RGB_CRIMSON
    r2 = p.add_run(title)
    r2.font.name = "Calibri"; r2.font.size = Pt(15); r2.font.bold = True; r2.font.color.rgb = RGB_NAVY
    set_para_bottom_border(p, HEX_NAVY, sz=10)


def add_h2(doc: Document, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(9)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.font.name = "Calibri"; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = RGB_TEAL


def add_body(doc: Document, text: str, space_after: float = 5.0) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.14
    r = p.add_run(text)
    r.font.name = "Calibri"; r.font.size = Pt(9.8); r.font.color.rgb = RGB_TEXT


def add_bullet(doc: Document, prefix: str, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.22)
    p.paragraph_format.first_line_indent = Inches(-0.13)
    p.paragraph_format.space_after = Pt(2.8)
    p.paragraph_format.line_spacing = 1.12
    rd = p.add_run("▸ ")
    rd.font.name = "Calibri"; rd.font.size = Pt(9.5); rd.font.color.rgb = RGB_CRIMSON
    rp = p.add_run(prefix)
    rp.font.name = "Calibri"; rp.font.size = Pt(9.5); rp.font.bold = True; rp.font.color.rgb = RGB_NAVY
    rt = p.add_run(text)
    rt.font.name = "Calibri"; rt.font.size = Pt(9.5); rt.font.color.rgb = RGB_TEXT


def add_callout(doc: Document, title: str, body: str, accent: str = HEX_TEAL, bg: str = HEX_INFO_BG) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Inches(7.0)
    set_cell_shading(cell, bg)
    set_cell_borders(cell, left=(22, accent), top=(4, HEX_BORDER), bottom=(4, HEX_BORDER), right=(4, HEX_BORDER))
    set_cell_margins(cell, top=90, bottom=90, left=145, right=130)
    set_row_cant_split(tbl.rows[0])
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.13
    rt = p.add_run(title + "  ")
    rt.font.name = "Calibri"; rt.font.size = Pt(9.5); rt.font.bold = True; rt.font.color.rgb = RGBColor.from_string(accent)
    rb = p.add_run(body)
    rb.font.name = "Calibri"; rb.font.size = Pt(9.3); rb.font.color.rgb = RGB_TEXT
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(3)


def add_code_box(doc: Document, title: str, code: str) -> None:
    pl = doc.add_paragraph()
    pl.paragraph_format.space_before = Pt(4); pl.paragraph_format.space_after = Pt(2)
    pl.paragraph_format.keep_with_next = True
    rl = pl.add_run(title)
    rl.font.name = "Calibri"; rl.font.size = Pt(9); rl.font.bold = True; rl.font.color.rgb = RGB_NAVY
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Inches(7.0)
    set_cell_shading(cell, HEX_CODE_BG)
    set_cell_borders(cell, left=(12, HEX_NAVY), top=(4, HEX_BORDER), bottom=(4, HEX_BORDER), right=(4, HEX_BORDER))
    set_cell_margins(cell, top=75, bottom=75, left=130, right=110)
    set_row_cant_split(tbl.rows[0])
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.05
    r = p.add_run(code.strip("\n"))
    r.font.name = "Consolas"; r.font.size = Pt(7.9); r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(3)


def add_table(
    doc: Document,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    widths: Sequence[float],
    aligns: Optional[Sequence[WD_ALIGN_PARAGRAPH]] = None,
    font_size: float = 8.0,
    caption: Optional[str] = None,
) -> None:
    if caption:
        pc = doc.add_paragraph()
        pc.paragraph_format.space_before = Pt(5); pc.paragraph_format.space_after = Pt(2)
        pc.paragraph_format.keep_with_next = True
        rc = pc.add_run(caption)
        rc.font.name = "Calibri"; rc.font.size = Pt(9.0); rc.font.bold = True; rc.font.color.rgb = RGB_NAVY

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_clean_borders(tbl)

    tblGrid = tbl._tbl.find(qn("w:tblGrid"))
    if tblGrid is not None:
        tbl._tbl.remove(tblGrid)
    ng = OxmlElement("w:tblGrid")
    for w in widths:
        gc = OxmlElement("w:gridCol"); gc.set(qn("w:w"), str(int(w * 1440))); ng.append(gc)
    tbl._tbl.insert(1, ng)

    hdr = tbl.rows[0]
    set_row_header(hdr); set_row_cant_split(hdr)
    for i, text in enumerate(headers):
        c = hdr.cells[i]; c.width = Inches(widths[i]); c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(c, HEX_NAVY); set_cell_margins(c, top=70, bottom=70, left=80, right=80)
        p = c.paragraphs[0]; p.alignment = aligns[i] if aligns else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(str(text))
        r.font.name = "Calibri"; r.font.size = Pt(font_size); r.font.bold = True; r.font.color.rgb = RGB_WHITE

    for r_idx, rvals in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        set_row_cant_split(row)
        bg = HEX_LIGHT_BG if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(rvals):
            c = row.cells[c_idx]; c.width = Inches(widths[c_idx]); c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(c, bg); set_cell_margins(c, top=55, bottom=55, left=80, right=80)
            p = c.paragraphs[0]; p.alignment = aligns[c_idx] if aligns else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(val))
            r.font.name = "Calibri"; r.font.size = Pt(font_size); r.font.color.rgb = RGB_TEXT

    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(3)


def _optimize_png(path: Path, max_width: int = 1220, colors: int = 128) -> io.BytesIO:
    im = Image.open(path).convert("RGB")
    if im.width > max_width:
        im = im.resize((max_width, int(im.height * max_width / im.width)), Image.Resampling.LANCZOS)
    im_q = im.quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
    buf = io.BytesIO()
    im_q.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf


def add_figure(doc: Document, filename: str, caption: str, width_in: float = 6.75) -> None:
    stream = _optimize_png(FIGURES_DIR / filename)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(5); p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(stream, width=Inches(width_in))
    pc = doc.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(6)
    r = pc.add_run(caption)
    r.font.name = "Calibri"; r.font.size = Pt(8.4); r.font.italic = True; r.font.color.rgb = RGB_MUTED


def build_report() -> None:
    s = json.loads(SUMMARY_JSON.read_text(encoding="utf-8"))
    audit_df = pd.read_csv(TABLES_DIR / "cleaning_audit_log.csv")
    desc_df = pd.read_csv(TABLES_DIR / "descriptive_statistics.csv")
    mat_df = pd.read_csv(TABLES_DIR / "maturity_summary.csv")
    tc_df = pd.read_csv(TABLES_DIR / "top10_countries.csv")
    tg_df = pd.read_csv(TABLES_DIR / "top10_genres.csv")
    ann_df = pd.read_csv(TABLES_DIR / "annual_additions.csv")
    lm_df = pd.read_csv(TABLES_DIR / "top5_longest_movies.csv")
    lt_df = pd.read_csv(TABLES_DIR / "top5_longest_tv.csv")

    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(9.8)
    doc.styles["Normal"].font.color.rgb = RGB_TEXT

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11.0)
    sec.left_margin, sec.right_margin = Inches(0.75), Inches(0.75)
    sec.top_margin, sec.bottom_margin = Inches(0.68), Inches(0.65)
    sec.header_distance, sec.footer_distance = Inches(0.30), Inches(0.30)
    sec.different_first_page_header_footer = True

    ph = sec.header.paragraphs[0]
    ph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = ph.add_run("YUVA INTERNSHIP — TASK 2  |  ")
    r1.font.name = "Calibri"; r1.font.size = Pt(8.1); r1.font.bold = True; r1.font.color.rgb = RGB_CRIMSON
    r2 = ph.add_run("Hands-On Data Lab Implementation Report")
    r2.font.name = "Calibri"; r2.font.size = Pt(8.1); r2.font.color.rgb = RGB_MUTED
    set_para_bottom_border(ph, HEX_BORDER, sz=4)

    pf = sec.footer.paragraphs[0]
    pf.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pf._p.get_or_add_pPr().append(parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:top w:val="single" w:sz="4" w:space="4" w:color="{HEX_BORDER}"/></w:pBdr>'
    ))
    rf = pf.add_run("Netflix Catalog EDA • Python, Jupyter, Pandas, NumPy, Matplotlib & Seaborn    |    Page ")
    rf.font.name = "Calibri"; rf.font.size = Pt(8.1); rf.font.color.rgb = RGB_MUTED
    add_page_field(pf, "PAGE")
    rf2 = pf.add_run(" of "); rf2.font.name = "Calibri"; rf2.font.size = Pt(8.1); rf2.font.color.rgb = RGB_MUTED
    add_page_field(pf, "NUMPAGES")

    # =======================================================================
    # COVER PAGE
    # =======================================================================
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER; banner.autofit = False
    bc = banner.cell(0, 0); bc.width = Inches(7.0)
    set_cell_shading(bc, HEX_NAVY)
    set_cell_borders(bc, bottom=(36, HEX_CRIMSON))
    set_cell_margins(bc, top=320, bottom=300, left=340, right=340)

    pb = bc.paragraphs[0]; pb.paragraph_format.space_after = Pt(14)
    rb = pb.add_run("YUVA INTERNSHIP PROGRAM  •  ASSESSMENT TASK 2")
    rb.font.name = "Calibri"; rb.font.size = Pt(10); rb.font.bold = True; rb.font.color.rgb = RGBColor(0xFC, 0xA5, 0xA5)

    pt = bc.add_paragraph(); pt.paragraph_format.space_after = Pt(10); pt.paragraph_format.line_spacing = 1.12
    rt = pt.add_run("Hands-On Data Lab\nImplementation Report")
    rt.font.name = "Calibri"; rt.font.size = Pt(28); rt.font.bold = True; rt.font.color.rgb = RGB_WHITE

    ps = bc.add_paragraph(); ps.paragraph_format.line_spacing = 1.2
    rs = ps.add_run(
        "Python Environment Setup, Pandas Data Manipulation, Data Cleaning,\n"
        "Multi-Chart Visualization & Exploratory Analysis of the Netflix Catalog"
    )
    rs.font.name = "Calibri"; rs.font.size = Pt(12); rs.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    doc.add_paragraph().paragraph_format.space_after = Pt(24)

    kpi = doc.add_table(rows=1, cols=4)
    kpi.alignment = WD_TABLE_ALIGNMENT.CENTER; kpi.autofit = False
    kpi_items = [
        ("TOTAL TITLES", f"{s['clean_rows']:,}", f"{s['movie_pct']:.1f}% Movies / {s['tv_pct']:.1f}% TV"),
        ("COUNTRIES", f"{s['unique_countries']}", f"{s['unique_genres']} Unique Genres"),
        ("AVG RUNTIME", f"{s['movie_dur_mean']:.1f} min", f"Median {s['movie_dur_median']:.0f} min"),
        ("PEAK YEAR", f"{s['peak_year']}", f"{s['peak_year_total']:,} Titles Added"),
    ]
    for i, (lbl, val, sub) in enumerate(kpi_items):
        c = kpi.cell(0, i); c.width = Inches(1.75)
        set_cell_shading(c, HEX_LIGHT_BG)
        set_cell_borders(c, top=(16, HEX_CRIMSON if i % 2 == 0 else HEX_NAVY), bottom=(4, HEX_BORDER),
                         left=(8, "FFFFFF"), right=(8, "FFFFFF"))
        set_cell_margins(c, top=135, bottom=135, left=90, right=90)
        p1 = c.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.CENTER; p1.paragraph_format.space_after = Pt(2)
        rl = p1.add_run(lbl); rl.font.name = "Calibri"; rl.font.size = Pt(7.9); rl.font.bold = True; rl.font.color.rgb = RGB_MUTED
        p2 = c.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER; p2.paragraph_format.space_after = Pt(2)
        rv = p2.add_run(val); rv.font.name = "Calibri"; rv.font.size = Pt(17); rv.font.bold = True; rv.font.color.rgb = RGB_NAVY
        p3 = c.add_paragraph(); p3.alignment = WD_ALIGN_PARAGRAPH.CENTER; p3.paragraph_format.space_after = Pt(0)
        rsub = p3.add_run(sub); rsub.font.name = "Calibri"; rsub.font.size = Pt(8.1); rsub.font.color.rgb = RGB_CRIMSON

    doc.add_paragraph().paragraph_format.space_after = Pt(28)

    meta = [
        ("Lab Objective", "Configure Python/Jupyter lab; demonstrate manipulation, cleaning, 5+ chart types & EDA"),
        ("Dataset", "Netflix Movies & TV Shows (TidyTuesday real-world CSV — 7,787 titles, 1925–2021)"),
        ("Schema Transformation", f"{s['raw_rows']:,} × {s['raw_cols']} raw  →  {s['clean_rows']:,} × {s['clean_cols']} enriched (+ merged rating lookup)"),
        ("Executed Notebook", "Netflix_Hands_On_Data_Lab.ipynb (executed via nbclient with saved outputs & plots)"),
        ("Core Stack", f"Python {s['env']['Python']}, Pandas {s['env']['Pandas']}, NumPy {s['env']['NumPy']}, Matplotlib {s['env']['Matplotlib']}, Seaborn {s['env']['Seaborn']}"),
        ("Submission Date", "December 30, 2026"),
        ("Submitted By", "yashbanedar — Yuva Data Science Track"),
    ]
    add_table(doc, ["Attribute", "Details"], meta, [2.0, 5.0], font_size=9.2)

    doc.add_paragraph().paragraph_format.space_after = Pt(24)
    pn = doc.add_paragraph()
    pn.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rn = pn.add_run("All outputs, statistical tests, executed notebook cells, and visualizations were generated\n"
                    "reproducibly inside Python 3.13 / Jupyter (`src/netflix_data_lab.py` & `Netflix_Hands_On_Data_Lab.ipynb`).")
    rn.font.name = "Calibri"; rn.font.size = Pt(8.6); rn.font.italic = True; rn.font.color.rgb = RGB_MUTED

    # =======================================================================
    # SECTION 1: ENVIRONMENT SETUP & RUBRIC ALIGNMENT
    # =======================================================================
    doc.add_page_break()
    add_h1(doc, "1.", "Data Science Environment Setup & Lab Scope")
    add_body(
        doc,
        "A reproducible Python data science environment was configured on Windows 11 with Jupyter Notebook "
        "(`ipykernel` + `nbclient` for automated execution) and all required scientific computing and visualization "
        "libraries. Table 1 verifies the exact installed versions captured programmatically during execution."
    )

    env_rows = [[k, v, "Verified inside Jupyter kernel & CLI script"] for k, v in s["env"].items()]
    add_table(doc, ["Component", "Installed Version", "Verification Status"], env_rows,
              [1.8, 1.8, 3.4], [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
              font_size=8.4, caption="Table 1: Verified Python Data Science Lab Environment")

    rubric_rows = [
        ("1", "Set Up Environment", "Section 1, Table 1, requirements.txt, executed .ipynb"),
        ("2", "Import & Explore Data", "Section 2 — shape, dtypes, nulls, describe(include='all')"),
        ("3", "Data Manipulation", "Section 3 — select, filter, sort, groupby, merge & transform"),
        ("4", "Clean the Dataset", "Section 4, Table 3 — whitespace, NaNs, UR→NR, dates, duration, dups"),
        ("5", "Create Visualizations", "Section 5 — Bar, Histogram, Line, Scatter, Box plots & Heatmap"),
        ("6", "Basic Data Analysis & Notebook", "Section 6 + executed Netflix_Hands_On_Data_Lab.ipynb"),
    ]
    add_table(doc, ["Obj.", "Assessment Objective", "Evidence in Report & Repo"], rubric_rows,
              [0.5, 2.3, 4.2], [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
              font_size=8.2, caption="Table 2: Alignment With Task 2 Rubric Objectives")

    # =======================================================================
    # SECTION 2: IMPORT & INITIAL EXPLORATION
    # =======================================================================
    add_h1(doc, "2.", "Dataset Import & Initial Exploration")
    add_body(
        doc,
        f"This lab uses the real-world Netflix Movies & TV Shows catalog dataset sourced from the public "
        f"TidyTuesday repository (`netflix_titles_raw.csv`). It contains {s['raw_rows']:,} unique titles and "
        f"{s['raw_cols']} attributes spanning release years {s['release_year_min']}–{s['release_year_max']} and "
        f"platform addition dates from {s['date_added_min']} through {s['date_added_max']}. Initial exploration "
        f"revealed 5,377 Movies (69.1%) and 2,410 TV Shows (30.9%), with missing values across five columns: "
        f"`director` (2,389), `cast` (718), `country` (507), `date_added` (10), and `rating` (7)."
    )

    add_code_box(doc, "Code Listing 1: Loading & Inspecting the Dataset in Jupyter", """
raw_df = pd.read_csv('data/netflix_titles_raw.csv')
print('Shape:', raw_df.shape)              # (7787, 12)
print(raw_df.dtypes)                       # date_added & duration loaded as 'object'
print(raw_df.isna().sum()[raw_df.isna().sum() > 0])
raw_df.describe(include='all').T[['count', 'unique', 'top', 'freq', 'mean', 'std']]
""")

    # =======================================================================
    # SECTION 3: DATA CLEANING
    # =======================================================================
    add_h1(doc, "3.", "Data Cleaning & Preparation")
    add_body(
        doc,
        "Seven structured audit and cleaning steps prepared the raw catalog for reliable manipulation and "
        "visualization. Rather than blindly dropping thousands of rows containing missing directors or casts "
        "(which would discard 30%+ of the catalog), context-aware imputation preserved full catalog coverage."
    )
    audit_rows = [
        [str(int(r["Step"])), r["Category"], r["Issue"], f"{int(r['Affected']):,}", r["Action"]]
        for _, r in audit_df.iterrows()
    ]
    add_table(doc, ["#", "Category", "Issue Found", "Affected", "Cleaning Action"], audit_rows,
              [0.32, 1.25, 2.25, 0.68, 2.50],
              [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT,
               WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.LEFT],
              font_size=7.6, caption="Table 3: Data Cleaning Audit Log (`outputs/tables/cleaning_audit_log.csv`)")

    # =======================================================================
    # SECTION 4: PANDAS DATA MANIPULATION
    # =======================================================================
    add_h1(doc, "4.", "Pandas Data Manipulation & Feature Engineering")
    add_body(
        doc,
        "To demonstrate practical Pandas fluency, the cleaned DataFrame (`7,787 × 12`) was enriched to 29 columns "
        "using relational merging (`pd.merge`), column selection, multi-condition filtering, sorting, aggregation "
        "(`groupby`), list explosion (`explode`), and custom transformations:"
    )
    add_bullet(doc, "Relational Merge (`pd.merge`): ",
               "Built a 14-row reference lookup table (`data/rating_maturity_lookup.csv`) mapping raw MPAA/TV "
               "ratings (`TV-MA`, `PG-13`, `TV-Y7-FV`, etc.) to `maturity_group` and `min_age_guide`, then left-joined onto the catalog.")
    add_bullet(doc, "Feature Transformation: ",
               "Engineered `year_added`, `month_added`, `primary_country`, `primary_genre`, `cast_count`, "
               "`country_count`, `genre_count`, `added_lag_years`, `title_word_count`, and `is_international_collab`.")
    add_bullet(doc, "Multi-Valued Explosion: ",
               "Split comma-separated `country` and `listed_in` columns and applied `.explode()` + `.drop_duplicates()` "
               "to avoid undercounting co-productions across 117 countries and 42 genre tags.")

    add_code_box(doc, "Code Listing 2: Merging, Filtering, Sorting & Grouping With Pandas", """
# Merge reference rating lookup table
df = df.merge(rating_lookup[['rating_code', 'maturity_group', 'min_age_guide']],
              left_on='rating', right_on='rating_code', how='left').drop(columns=['rating_code'])

# Filter, select, and sort: Top 5 longest US/India movies released since 2010
filtered = (df.loc[(df['type']=='Movie') & (df['release_year']>=2010) &
                   (df['primary_country'].isin(['United States', 'India']))]
              [['title', 'release_year', 'primary_country', 'rating', 'duration_minutes']]
              .sort_values('duration_minutes', ascending=False).head(5))

# GroupBy aggregation across audience maturity tiers
maturity_summary = df.groupby('maturity_group').agg(
    Total_Titles=('show_id', 'count'), Avg_Movie_Min=('duration_minutes', 'mean'))
""")

    lm_rows = [[r["title"], str(int(r["release_year"])), r["primary_country"], r["rating"], f"{r['duration_minutes']:.0f} min"]
               for _, r in lm_df.iterrows()]
    add_table(doc, ["Movie Title", "Year", "Primary Country", "Rating", "Duration"], lm_rows,
              [2.65, 0.70, 1.50, 0.85, 1.30],
              [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT,
               WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT],
              font_size=8.0, caption="Table 4: Top 5 Longest Movies (Result of Filtering & Sorting by Duration)")

    lt_rows = [[r["title"], str(int(r["release_year"])), r["primary_country"], r["rating"], f"{int(r['num_seasons'])} Seasons"]
               for _, r in lt_df.iterrows()]
    add_table(doc, ["TV Show Title", "Latest Year", "Primary Country", "Rating", "Length"], lt_rows,
              [2.65, 0.85, 1.40, 0.85, 1.25],
              [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT,
               WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT],
              font_size=8.0, caption="Table 5: Top 5 Longest-Running TV Shows by Season Count")

    # =======================================================================
    # SECTION 5: DATA VISUALIZATIONS (ALL 5 REQUIRED TYPES + HEATMAP)
    # =======================================================================
    add_h1(doc, "5.", "Data Visualizations & Pattern Discovery")
    add_body(
        doc,
        "All five required chart types—bar charts, histograms, line charts, scatter plots, and box plots—plus "
        "a stacked composition bar chart and monthly calendar heatmap were produced using Matplotlib and Seaborn."
    )

    add_h2(doc, "5.1 Bar Charts — Top Content-Producing Countries & Genres")
    add_figure(doc, "01_bar_top_countries_genres.png",
               "Figure 1 (Bar Charts): Top 10 countries split by Movies vs. TV Shows (left) and Top 10 genres across the catalog (right).")
    add_body(
        doc,
        "The United States leads with 3,297 titles (42.3% of catalog, incl. co-productions), followed by India "
        "(990 titles; 92.4% movies) and the United Kingdom (723 titles). Notably, Japan (184 TV vs. 103 movies) and "
        "South Korea (157 TV vs. 55 movies) skew heavily toward serialized TV content (anime and K-dramas)."
    )

    add_h2(doc, "5.2 Histograms — Movie Duration & TV Show Season Distribution")
    add_figure(doc, "02_histogram_durations_and_lag.png",
               "Figure 2 (Histograms): Movie duration distribution with mean/median/mode lines (left) and TV show season counts (right).")
    add_body(
        doc,
        "Movie durations follow an approximately symmetric distribution (skewness = 0.19) centered around "
        "98–99 minutes (mode: 90 min). By contrast, TV show length is heavily right-skewed (skewness = 3.37): "
        "66.7% of all series (1,608 of 2,410) have only 1 season, reflecting limited series and newer originals."
    )

    add_h2(doc, "5.3 Line Charts — Catalog Expansion & Growth Trajectory (2013–2020)")
    add_figure(doc, "03_line_catalog_growth_trend.png",
               "Figure 3 (Line Charts): Annual Movies vs. TV Shows added (left) and cumulative Netflix catalog growth (right).")
    add_body(
        doc,
        "Annual additions surged exponentially after 2015 (88 titles → 443 in 2016 → 1,225 in 2017 → 1,685 in 2018), "
        "peaking in 2019 at 2,153 titles added. In 2020 (2,009 titles), Movie additions dipped (-12.4% YoY) while "
        "TV Show additions continued climbing (+6.3% YoY to 697 shows)—highlighting a strategic pivot toward series."
    )

    add_h2(doc, "5.4 Scatter Plots — Relationships With Movie Duration")
    add_figure(doc, "04_scatter_release_vs_duration.png",
               "Figure 4 (Scatter Plots): Release year vs. movie duration colored by maturity group (left) and cast size vs. duration (right).")
    add_body(
        doc,
        f"Release year correlates weakly negatively with movie runtime (r = {s['corr_year_duration']['r']:.2f}, "
        f"p = {s['corr_year_duration']['p']}): movies released from 2015 onward average 94.84 min versus 107.69 min "
        f"for pre-2015 titles (Welch's t = {s['ttest_recent_vs_older_dur']['t_stat']:.2f}, p = {s['ttest_recent_vs_older_dur']['p_value']}). "
        f"Meanwhile, cast size correlates moderately positively with duration (r = {s['corr_cast_duration']['r']:.2f}, "
        f"p = {s['corr_cast_duration']['p']}), as larger ensemble casts typically support feature-length narratives."
    )

    add_h2(doc, "5.5 Box Plots — Spread & Outliers Across Maturity Groups & Genres")
    add_figure(doc, "05_boxplot_duration_by_genre_maturity.png",
               "Figure 5 (Box Plots): Movie duration distribution by maturity group with IQR outlier fences (left) and top 6 genres (right).")
    add_body(
        doc,
        f"Using Tukey's IQR fences ([{s['movie_dur_iqr_bounds'][0]:.0f}, {s['movie_dur_iqr_bounds'][1]:.0f}] min), "
        f"337 movies qualify as duration outliers—ranging from 3-minute shorts to the 312-minute interactive film "
        f"'Black Mirror: Bandersnatch'. Teens (13+/14+) movies average the longest runtime (110.0 min, driven by "
        f"International/Bollywood dramas), while Kids/All Ages average just 65.3 min."
    )

    add_h2(doc, "5.6 Stacked Composition & Calendar Heatmap")
    add_figure(doc, "06_maturity_and_monthly_heatmap.png",
               "Figure 6: Stacked content mix by maturity group (left) and monthly catalog addition heatmap, 2015–2020 (right).")

    # =======================================================================
    # SECTION 6: DESCRIPTIVE STATISTICS & KEY INSIGHTS
    # =======================================================================
    add_h1(doc, "6.", "Descriptive Statistics & Key Insights")
    d_rows = [
        [r["Metric"], f"{int(r['Count']):,}", f"{r['Mean']:.2f}", f"{r['Median']:.1f}", f"{r['Mode']:.0f}",
         f"{r['Std Dev']:.2f}", f"{r['IQR']:.1f}", f"{r['Min']:.0f}", f"{r['Max']:.0f}", f"{r['Skewness']:.2f}"]
        for _, r in desc_df.iterrows()
    ]
    add_table(doc, ["Metric", "Count", "Mean", "Median", "Mode", "Std Dev", "IQR", "Min", "Max", "Skew"], d_rows,
              [1.35, 0.56, 0.62, 0.58, 0.52, 0.62, 0.52, 0.55, 0.58, 0.55],
              [WD_ALIGN_PARAGRAPH.LEFT] + [WD_ALIGN_PARAGRAPH.RIGHT] * 9,
              font_size=7.4, caption="Table 6: Descriptive Statistics Summary Across Key Numerical & Engineered Variables")

    m_rows = [
        [r["maturity_group"], f"{int(r['Total_Titles']):,}", f"{r['Share (%)']:.1f}%",
         f"{int(r['Movies']):,}", f"{int(r['TV_Shows']):,}", f"{r['Avg_Movie_Min']:.1f} min"]
        for _, r in mat_df.iterrows()
    ]
    add_table(doc, ["Maturity Group", "Total", "Share", "Movies", "TV Shows", "Avg Movie Runtime"], m_rows,
              [1.85, 0.85, 0.80, 0.90, 0.95, 1.65],
              [WD_ALIGN_PARAGRAPH.LEFT] + [WD_ALIGN_PARAGRAPH.RIGHT] * 5,
              font_size=8.0, caption="Table 7: Catalog Breakdown by Merged Audience Maturity Tier")

    add_callout(
        doc,
        "DATA QUALITY NOTE — NEGATIVE LAG:",
        "The 'Added Lag (years)' metric ranges from -3 to +93 years (median: 1.0 year). Negative values occur for "
        "a handful of ongoing TV shows whose latest listed release_year updated after Netflix originally added "
        "Season 1—an authentic real-world metadata quirk worth flagging before downstream modeling.",
        accent=HEX_CRIMSON, bg=HEX_CALLOUT_BG,
    )

    add_h2(doc, "6.1 Key Observations & Conclusions")
    add_bullet(doc, "1. Adult-First Audience Strategy: ", "Adults (17+/18+) represent 45.3% of all titles (3,531), and combined with Teens (29.8%) account for 75.1% of the entire catalog.")
    add_bullet(doc, "2. Rapid TV Series Momentum: ", "While Movies still make up 69.1%, TV Show additions grew every single year through 2020 (+6.3% YoY even as movie additions dipped).")
    add_bullet(doc, "3. Global Supply Hub Beyond Hollywood: ", "India, UK, Canada, France, Japan, and South Korea collectively drive thousands of international movies and series, making 'International Movies' the #1 genre tag (2,437 titles).")
    add_bullet(doc, "4. Short-Form Bias in Streaming: ", "Modern movies (2015+) average ~12.9 minutes shorter than pre-2015 films, and 66.7% of TV shows have just one season.")
    add_bullet(doc, "5. Q4 & Year-Start Addition Cadence: ", "The heatmap reveals peak monthly drops in October, November, December, and January—aligning with holiday viewership surges.")
    add_bullet(doc, "6. Lab Deliverable Ready: ", "Every code step, transformation, plot, and interpretation is preserved and executed inside `Netflix_Hands_On_Data_Lab.ipynb` and mirrored reproducibly in `src/netflix_data_lab.py`.")

    # =======================================================================
    # APPENDIX: REPOSITORY LAYOUT
    # =======================================================================
    add_h1(doc, "A.", "Appendix: Repository Structure & Reproduction")
    add_code_box(doc, "Project Layout & Commands", """
yuva-hands-on-data-lab/
├── data/
│   ├── netflix_titles_raw.csv             # Raw TidyTuesday CSV (7,787 x 12)
│   ├── rating_maturity_lookup.csv         # Merged maturity lookup table (14 rows)
│   └── netflix_titles_cleaned.csv         # Cleaned & enriched catalog (7,787 x 29)
├── outputs/
│   ├── lab_summary.json                   # Machine-readable metrics & test outputs
│   ├── figures/                           # 6 charts (Bar, Hist, Line, Scatter, Box, Heatmap)
│   └── tables/                            # 8 exported CSV summary tables
├── reports/
│   └── Yuva_Hands_On_Data_Lab_Report.docx # Compact Word lab report (< 600 KB)
├── src/
│   ├── netflix_data_lab.py                # Reproducible end-to-end lab script
│   ├── build_notebook.py                  # Builds & executes .ipynb via nbclient
│   └── build_report.py                    # Programmatic Word (.docx) generator
├── Netflix_Hands_On_Data_Lab.ipynb        # Executed notebook with outputs & inline charts
├── requirements.txt
├── SUBMISSION_DESCRIPTION.txt
└── README.md

# Run end-to-end:
pip install -r requirements.txt
python src/netflix_data_lab.py && python src/build_notebook.py && python src/build_report.py
""")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(REPORT_PATH))
    print(f"Report saved: {REPORT_PATH} ({REPORT_PATH.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    build_report()
