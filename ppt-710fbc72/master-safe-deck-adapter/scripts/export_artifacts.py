"""Render editable SVG or PPTX and record the resulting file properties."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import fitz


def export(source, out, dpi):
    if not 72 <= dpi <= 1200:
        raise ValueError('DPI must be in 72..1200')
    out.mkdir(parents=True, exist_ok=True)
    pdf = out / (source.stem + '.pdf')
    if source.suffix.lower() == '.svg':
        inkscape = shutil.which('inkscape')
        if inkscape:
            subprocess.run([inkscape, str(source), f'--export-filename={pdf}'], check=True, timeout=90)
            renderer = 'Inkscape'
        else:
            with fitz.open(source) as svg:
                pdf.write_bytes(svg.convert_to_pdf())
            renderer = 'MuPDF SVG'
    elif source.suffix.lower() == '.pptx':
        office = shutil.which('soffice') or shutil.which('libreoffice')
        if not office:
            raise RuntimeError('LibreOffice executable missing. Use another real renderer and record it.')
        with TemporaryDirectory() as temporary:
            profile = (Path(temporary)/'profile').as_uri()
            subprocess.run([office, f'-env:UserInstallation={profile}', '--headless', '--convert-to',
                            'pdf', '--outdir', temporary, str(source.resolve())], check=True, timeout=120)
            shutil.copyfile(Path(temporary)/pdf.name, pdf)
        renderer = 'LibreOffice'
    else:
        raise ValueError('Expected SVG or PPTX')
    manifest = {'source':source.name, 'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                'pdf':pdf.name, 'renderer':renderer, 'mupdf_version':fitz.VersionBind,
                'dpi':dpi, 'pages':[]}
    with fitz.open(pdf) as document:
        if not len(document):
            raise ValueError('Rendered document has no pages')
        for i, page in enumerate(document,1):
            if page.rect.width*page.rect.height*(dpi/72)**2 > 32_000_000:
                raise ValueError(f'Page {i} exceeds safe raster size at {dpi} DPI')
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            png = out / f'{source.stem}-{i:02}.png'
            pix.save(png)
            manifest['pages'].append({'page':i, 'file':png.name, 'pixels':[pix.width,pix.height],
                                      'points':[page.rect.width,page.rect.height],
                                      'selectable_chars':len(page.get_text().strip())})
    (out/f'{source.stem}-export.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--dpi',type=int,default=150)
    args = parser.parse_args()
    print(json.dumps(export(args.source,args.output,args.dpi),indent=2))
