# -*- coding: utf-8 -*-
"""
Generator konten Bab IV & Bab V (OOXML) untuk disisipkan ke document.xml
laporan yang sudah ada. Mengikuti persis pola formatting yang dipakai di
Bab I-III: font Times New Roman 12pt (sz=24), spasi 1.5 (line=360 auto),
first-line indent 720 twips, rata kiri-kanan (jc=both), heading center-bold
untuk Heading1, numId=14 untuk bullet list (abstractNumId=1, aman dipakai
ulang karena bullet tidak punya masalah restart-counter).
"""
import html


def esc(text: str) -> str:
    return html.escape(text, quote=False).replace("'", "&#x2019;").replace('"', "&#x201D;")


RUN_BASE = '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
RUN_BOLD = '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
RUN_ITALIC = '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:i/><w:iCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
RUN_BOLDITALIC = '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:i/><w:iCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'

_bm_counter = [200]  # mulai dari id aman (dokumen asli pakai < 30)


def _next_bm():
    _bm_counter[0] += 1
    return _bm_counter[0]


def run(text, style="normal"):
    rpr = {"normal": RUN_BASE, "bold": RUN_BOLD, "italic": RUN_ITALIC,
           "bolditalic": RUN_BOLDITALIC}[style]
    return f'<w:r>{rpr}<w:t xml:space="preserve">{esc(text)}</w:t></w:r>'


def runs_from_segments(segments):
    """segments: list of (text, style) tuples -> gabungan runs."""
    return "".join(run(t, s) for t, s in segments)


def heading1(bab_label, title):
    bm1, bm2 = _next_bm(), _next_bm()
    xml = f'''
    <w:p><w:pPr><w:pStyle w:val="Heading1"/><w:jc w:val="center"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:color w:val="auto"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>
      <w:bookmarkStart w:id="{bm1}" w:name="_Toc{bm1}bab45"/>
      <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:color w:val="auto"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>{esc(bab_label)}</w:t></w:r>
      <w:bookmarkEnd w:id="{bm1}"/>
    </w:p>
    <w:p><w:pPr><w:pStyle w:val="Heading1"/><w:jc w:val="center"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:color w:val="auto"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>
      <w:bookmarkStart w:id="{bm2}" w:name="_Toc{bm2}bab45"/>
      <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:color w:val="auto"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>{esc(title)}</w:t></w:r>
      <w:bookmarkEnd w:id="{bm2}"/>
    </w:p>'''
    return xml


def heading2(text):
    bm = _next_bm()
    return f'''
    <w:p><w:pPr><w:pStyle w:val="Heading2"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:color w:val="auto"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>
      <w:bookmarkStart w:id="{bm}" w:name="_Toc{bm}bab45"/>
      <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:color w:val="auto"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>{esc(text)}</w:t></w:r>
      <w:bookmarkEnd w:id="{bm}"/>
    </w:p>'''


def heading3(text):
    bm = _next_bm()
    return f'''
    <w:p><w:pPr><w:pStyle w:val="Heading3"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:color w:val="auto"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>
      <w:bookmarkStart w:id="{bm}" w:name="_Toc{bm}bab45"/>
      <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:color w:val="auto"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>{esc(text)}</w:t></w:r>
      <w:bookmarkEnd w:id="{bm}"/>
    </w:p>'''


def para(segments, indent=True, center=False):
    """segments: str atau list of (text, style)."""
    if isinstance(segments, str):
        segments = [(segments, "normal")]
    jc = 'center' if center else 'both'
    ind = '<w:ind w:firstLine="720"/>' if (indent and not center) else ''
    body = runs_from_segments(segments)
    return f'''
    <w:p><w:pPr><w:spacing w:line="360" w:lineRule="auto"/>{ind}<w:jc w:val="{jc}"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>{body}</w:p>'''


def bullet(segments):
    if isinstance(segments, str):
        segments = [(segments, "normal")]
    body = runs_from_segments(segments)
    return f'''
    <w:p><w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="14"/></w:numPr><w:spacing w:line="360" w:lineRule="auto"/><w:jc w:val="both"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>{body}</w:p>'''


def spacer():
    return '<w:p><w:pPr><w:spacing w:line="360" w:lineRule="auto"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr></w:p>'


def caption(text):
    return f'''
    <w:p><w:pPr><w:spacing w:line="240" w:lineRule="auto"/><w:jc w:val="center"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr></w:pPr>
    <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr><w:t xml:space="preserve">{esc(text)}</w:t></w:r>
    </w:p>'''


def image_paragraph(rid, width_emu, height_emu, doc_pr_id, name, descr):
    return f'''
    <w:p><w:pPr><w:spacing w:line="240" w:lineRule="auto"/><w:jc w:val="center"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr></w:pPr>
      <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/><w:noProof/></w:rPr>
        <w:drawing>
          <wp:inline distT="0" distB="0" distL="0" distR="0">
            <wp:extent cx="{width_emu}" cy="{height_emu}"/>
            <wp:effectExtent l="0" t="0" r="0" b="0"/>
            <wp:docPr id="{doc_pr_id}" name="{esc(name)}" descr="{esc(descr)}"/>
            <wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>
            <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
              <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
                <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
                  <pic:nvPicPr>
                    <pic:cNvPr id="{doc_pr_id}" name="{esc(name)}"/>
                    <pic:cNvPicPr/>
                  </pic:nvPicPr>
                  <pic:blipFill>
                    <a:blip r:embed="{rid}"/>
                    <a:stretch><a:fillRect/></a:stretch>
                  </pic:blipFill>
                  <pic:spPr>
                    <a:xfrm><a:off x="0" y="0"/><a:ext cx="{width_emu}" cy="{height_emu}"/></a:xfrm>
                    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                  </pic:spPr>
                </pic:pic>
              </a:graphicData>
            </a:graphic>
          </wp:inline>
        </w:drawing>
      </w:r>
    </w:p>'''


def table(headers, rows, col_widths):
    total = sum(col_widths)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths)

    def cell(text, bold=False, width=1000, shaded=False):
        rpr_open = '<w:b/><w:bCs/>' if bold else ''
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>' if shaded else ''
        return f'''<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shd}<w:tcMar><w:top w:w="80" w:type="dxa"/><w:left w:w="90" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tcMar><w:vAlign w:val="center"/></w:tcPr>
          <w:p><w:pPr><w:spacing w:line="240" w:lineRule="auto"/><w:jc w:val="left"/><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>{rpr_open}<w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr></w:pPr>
          <w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>{rpr_open}<w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr><w:t xml:space="preserve">{esc(str(text))}</w:t></w:r>
          </w:p></w:tc>'''

    header_row = '<w:tr><w:trPr><w:tblHeader/></w:trPr>' + "".join(
        cell(h, bold=True, width=w, shaded=True) for h, w in zip(headers, col_widths)
    ) + '</w:tr>'
    body_rows = ""
    for row in rows:
        body_rows += '<w:tr>' + "".join(
            cell(v, width=w) for v, w in zip(row, col_widths)
        ) + '</w:tr>'

    return f'''
    <w:tbl>
      <w:tblPr>
        <w:tblW w:w="{total}" w:type="dxa"/>
        <w:tblBorders>
          <w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:insideH w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:insideV w:val="single" w:sz="6" w:space="0" w:color="000000"/>
        </w:tblBorders>
        <w:tblLayout w:type="fixed"/>
        <w:tblLook w:val="0600" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="1" w:noVBand="1"/>
      </w:tblPr>
      <w:tblGrid>{grid}</w:tblGrid>
      {header_row}
      {body_rows}
    </w:tbl>
    {spacer()}'''
