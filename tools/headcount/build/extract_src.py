"""Rebuild src/<sheet>.pdf and png/ renders from Rev 3 markup or coverage PDFs (plan sheets aren't in git).
python3 build/extract_src.py OUT1.pdf [OUT2.pdf ...]
Each page: the last overlay block (q 1 0 0 1 -1296 -864 cm ...) is cut off, the sheet is named from the page's
revit_metadata_view_sheet_number (A-110 -> A-110_1A via heads.U; A-601/A-603 as is), then rendered at 144 dpi.
Pages with no sheet number (covers) are skipped and listed."""
import os; C4=os.environ.get('C4', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
import sys, re; sys.path.insert(0,C4+'build')
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ContentStream
from heads import U
BYNUM={d['sheet'].split('_')[0]:d['sheet'] for d in U.values()}
def main(paths):
    import fitz
    os.makedirs(C4+'src',exist_ok=True); os.makedirs(C4+'png',exist_ok=True); done=[]; skipped=[]
    for path in paths:
        for i,pg in enumerate(PdfReader(path).pages):
            sn=str(pg.get('/revit_metadata_view_sheet_number') or '').replace('\x00','').strip()
            name=BYNUM.get(sn, sn if sn in ('A-601','A-603') else None)
            if not name: skipped.append(f'{os.path.basename(path)} p{i+1} ({sn or "no sheet number"})'); continue
            data=pg.get_contents().get_data()
            cuts=[m.start() for m in re.finditer(rb'q\s+1 0(\.0)? 0(\.0)? 1 -1296 -864 cm',data)]
            if cuts:
                cs=ContentStream(None,pg.pdf); cs.set_data(data[:cuts[-1]]); pg.replace_contents(cs)
            w=PdfWriter(); w.add_page(pg); w.write(C4+f'src/{name}.pdf')
            png=C4+(f'png/U_{name}-1.png' if '_' in name else f'png/{name}-1.png')
            fitz.open(C4+f'src/{name}.pdf')[0].get_pixmap(dpi=144).save(png); done.append(name)
    print('wrote:',', '.join(done)); 
    if skipped: print('skipped:','; '.join(skipped))
if __name__=='__main__': main(sys.argv[1:])
