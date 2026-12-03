"""Small helpers to fill the official CS424 .docx templates in place.

The templates are filled, never rebuilt: headings, tables and their order stay
as Moodle shipped them. Rows are added by deep-copying an existing row so the
template's cell formatting is kept.
"""
import copy
import os
import subprocess
import tempfile

import docx
from docx.table import Table
from docx.text.paragraph import Paragraph


def load(path):
    return docx.Document(path)


def tables(doc):
    return doc.tables


def set_cell(cell, text, bold=None):
    """Replace a cell's text. '\n' starts a new paragraph in the same cell.

    The first paragraph's style and first run's formatting are reused, so the
    template's font and size are kept.
    """
    paras = cell.paragraphs
    first = paras[0]
    run_fmt = first.runs[0]._r.rPr if first.runs and first.runs[0]._r.rPr is not None else None
    for p in paras[1:]:
        p._element.getparent().remove(p._element)
    for r in list(first.runs):
        r._r.getparent().remove(r._r)
    lines = str(text).split("\n")
    for i, line in enumerate(lines):
        p = first if i == 0 else cell.add_paragraph(style=first.style)
        run = p.add_run(line)
        if run_fmt is not None:
            run._r.insert(0, copy.deepcopy(run_fmt))
        if bold is not None:
            run.bold = bold


def ensure_rows(table, n_rows, template_row=-1):
    """Make the table have at least n_rows rows (header included) by copying a row."""
    while len(table.rows) < n_rows:
        src = table.rows[template_row]._tr
        table._tbl.append(copy.deepcopy(src))
    return table


def trim_rows(table, n_rows):
    while len(table.rows) > n_rows:
        tr = table.rows[-1]._tr
        tr.getparent().remove(tr)


def fill_rows(table, rows, start=1):
    """Write a list of row value lists starting at row `start`; grows/shrinks the table."""
    ensure_rows(table, start + len(rows))
    trim_rows(table, start + len(rows))
    for i, values in enumerate(rows):
        cells = table.rows[start + i].cells
        for j, v in enumerate(values):
            if v is not None:
                set_cell(cells[j], v)


def fill_kv(table, mapping, key_col=0, val_col=1):
    """Fill a two-column 'Item | Your answer' table by matching the item text (prefix match)."""
    for row in table.rows:
        key = row.cells[key_col].text.strip()
        for k, v in mapping.items():
            if key.lower().startswith(k.lower()):
                set_cell(row.cells[val_col], v)


def iter_blocks(doc):
    for el in doc.element.body.iterchildren():
        if el.tag.endswith('}p'):
            yield Paragraph(el, doc)
        elif el.tag.endswith('}tbl'):
            yield Table(el, doc)


def find_paragraph(doc, startswith):
    for p in doc.paragraphs:
        if p.text.strip().startswith(startswith):
            return p
    raise KeyError(startswith)


def insert_paragraph_after(par, text="", style=None):
    """Insert a new paragraph directly after `par` and return it."""
    new_p = copy.deepcopy(par._p)
    for child in list(new_p):
        if not child.tag.endswith('}pPr'):
            new_p.remove(child)
    par._p.addnext(new_p)
    np = Paragraph(new_p, par._parent)
    if style is not None:
        np.style = style
    if text:
        np.add_run(text)
    return np


def insert_picture_after(par, image_path, width_inches=6.3):
    from docx.shared import Inches
    np = insert_paragraph_after(par)
    np.add_run().add_picture(image_path, width=Inches(width_inches))
    return np


def shrink_table(table, pt=9):
    from docx.shared import Pt
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(pt)


def set_col_widths(table, widths_in):
    """Set fixed column widths (inches) on grid and every cell."""
    from docx.shared import Inches
    from docx.oxml.ns import qn
    grid = table._tbl.tblGrid
    for gc, w in zip(grid.findall(qn('w:gridCol')), widths_in):
        gc.set(qn('w:w'), str(int(w * 1440)))
    for row in table.rows:
        for cell, w in zip(row.cells, widths_in):
            cell.width = Inches(w)


def add_table_after(doc, anchor, header, rows, widths_in=None, font_pt=9, caption=None):
    """Create a 'Table Grid' table (header shaded like the templates) right after
    `anchor` (a Paragraph or Table). Optionally put a caption paragraph first."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.style = doc.tables[0].style
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.text = h
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), 'F2F2F2')
        c._tc.get_or_add_tcPr().append(shd)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement('w:tblHeader'))
    for i, values in enumerate(rows):
        for j, v in enumerate(values):
            lines = str(v).split("\n")
            cell = t.rows[i + 1].cells[j]
            cell.text = lines[0]
            for line in lines[1:]:
                cell.add_paragraph(line)
    if widths_in:
        set_col_widths(t, widths_in)
    shrink_table(t, font_pt)
    anchor_el = anchor._p if isinstance(anchor, Paragraph) else anchor._tbl
    if caption:
        cap = doc.add_paragraph(caption)
        for r in cap.runs:
            r.bold = True
        anchor_el.addnext(cap._p)
        cap._p.addnext(t._tbl)
    else:
        anchor_el.addnext(t._tbl)
    return t


def to_pdf(docx_path, outdir=None):
    """Export with LibreOffice using a private profile (the shared one can hang)."""
    outdir = outdir or os.path.dirname(os.path.abspath(docx_path))
    profile = os.path.join(tempfile.gettempdir(), "cs424-lo-profile")
    subprocess.run(
        ["soffice", f"-env:UserInstallation=file://{profile}", "--headless",
         "--convert-to", "pdf", "--outdir", outdir, docx_path],
        check=True, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return os.path.join(outdir, os.path.splitext(os.path.basename(docx_path))[0] + ".pdf")
