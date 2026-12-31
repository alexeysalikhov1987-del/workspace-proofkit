"""Local PDF route. Docling native pipeline, ruled tables and Tesseract OCR."""
import argparse, subprocess, tempfile, importlib.metadata as md
from pathlib import Path
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--version', action='version', version='Docling Slim ' + md.version('docling-slim'))
p.add_argument('pdf', type=Path)
p.add_argument('-o', '--output', type=Path, required=True)
p.add_argument('--ocr', action='store_true', help='Use OCR for all pages')
p.add_argument('--lang', default='eng', help='Tesseract language list, for example eng or rus+eng')
a = p.parse_args()
if not a.pdf.is_file() or a.pdf.suffix.lower() != '.pdf':
    p.error('Local PDF required')
import pdfplumber, pypdfium2 as pdfium
if a.output.exists():
    p.error('Use a new directory')
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.pipeline.native_pdf_pipeline import NativePdfPipeline
from docling.datamodel.pipeline_options import NativePdfPipelineOptions
from docling_core.types.doc import DoclingDocument, DocItemLabel, TableData, TableCell
fmt = PdfFormatOption(pipeline_cls=NativePdfPipeline, pipeline_options=NativePdfPipelineOptions(parser_threads=2, generate_picture_images=False))
raw = DocumentConverter(allowed_formats=[InputFormat.PDF], format_options={InputFormat.PDF: fmt}).convert(a.pdf).document
doc = DoclingDocument(name=a.pdf.stem)
with pdfplumber.open(a.pdf) as src, pdfium.PdfDocument(a.pdf) as img:
    for i, page in enumerate(src.pages):
        entries = []
        native = [t for t in raw.texts if t.prov and t.prov[0].page_no == i + 1 and t.text.strip()]
        if a.ocr or not native:
            with tempfile.TemporaryDirectory() as work:
                imgfile = Path(work) / 'page.png'
                img[i].render(scale=min(3, 3500 / max(page.width, page.height))).to_pil().save(imgfile)
                body = subprocess.check_output(['tesseract', str(imgfile), 'stdout', '-l', a.lang], text=True, timeout=90).strip()
                if not body:
                    raise ValueError(f'No OCR text on page {i + 1}')
                doc.add_text(label=DocItemLabel.TEXT, text=body)
                print('OCR', i + 1, 'verify layout manually')
            continue
        tables = page.find_tables()
        for t in native:
            bb = t.prov[0].bbox.to_top_left_origin(page_height=page.height)
            x, y = ((bb.l + bb.r) / 2, (bb.t + bb.b) / 2)
            if not any((t.bbox[0] <= x <= t.bbox[2] and t.bbox[1] <= y <= t.bbox[3] for t in tables)):
                entries.append((y, bb.l, t.text))
        for tab in tables:
            entries.append((tab.bbox[1], tab.bbox[0], tab.extract()))
        for _, __, e in sorted(entries, key=lambda r: r[:2]):
            if isinstance(e, str):
                doc.add_text(label=DocItemLabel.TEXT, text=e)
            else:
                cells = [TableCell(text=v or '', start_row_offset_idx=r, end_row_offset_idx=r + 1, start_col_offset_idx=c, end_col_offset_idx=c + 1, column_header=r == 0) for r, row in enumerate(e) for c, v in enumerate(row)]
                doc.add_table(data=TableData(num_rows=len(e), num_cols=len(e[0]), table_cells=cells))
        print('Native', i + 1, len(native), 'Tables', len(tables))
if not doc.texts and (not doc.tables):
    raise ValueError('No text extracted')
a.output.mkdir(exist_ok=True, parents=True)
for ext, body in [('md', doc.export_to_markdown()), ('json', doc.model_dump_json(indent=2))]:
    with (a.output / (a.pdf.stem + '.' + ext)).open('x', encoding='utf-8') as f:
        f.write(body)
