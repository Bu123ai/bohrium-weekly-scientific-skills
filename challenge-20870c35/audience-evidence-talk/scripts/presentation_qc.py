"""Inspect an actual PPTX package for structural and editability problems."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

P = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'


def audit(path: Path) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    slides: list[dict] = []
    try:
        with ZipFile(path) as z:
            names = set(z.namelist())
            candidates = sorted((n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)),
                                key=lambda n: int(re.search(r'(\d+)\.xml$', n).group(1)))
            if not candidates:
                errors.append('no slides')
            if 'ppt/presentation.xml' not in names:
                errors.append('missing presentation.xml')
            for name in candidates:
                try:
                    root = ET.fromstring(z.read(name))
                except ET.ParseError:
                    errors.append(f'invalid slide XML: {name}')
                    continue
                texts = [t.text or '' for t in root.iter(A + 't')]
                shapes = sum(1 for _ in root.iter(P + 'sp'))
                pictures = sum(1 for _ in root.iter(P + 'pic'))
                placeholder_count = sum(1 for _ in root.iter(P + 'ph'))
                number = int(re.search(r'(\d+)\.xml$', name).group(1))
                rels = f'ppt/slides/_rels/slide{number}.xml.rels'
                has_layout = rels in names and b'slideLayout' in z.read(rels)
                if not has_layout:
                    errors.append(f'slide {number} lacks layout relationship')
                if shapes + pictures == 0:
                    warnings.append(f'slide {number} has no editable shapes or pictures')
                if len(''.join(texts).strip()) == 0:
                    warnings.append(f'slide {number} has no selectable text')
                notes = f'ppt/notesSlides/notesSlide{number}.xml'
                slides.append({'number': number, 'shapes': shapes, 'pictures': pictures,
                               'placeholders': placeholder_count, 'text_chars': len(''.join(texts)),
                               'has_layout': has_layout, 'has_notes': notes in names})
    except (OSError, ValueError) as exc:
        errors.append(f'cannot read PPTX: {exc}')
    return {'ok': not errors, 'errors': errors, 'warnings': warnings,
            'slide_count': len(slides), 'slides': slides}


if __name__ == '__main__':
    report = audit(Path(sys.argv[1]))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report['ok'] else 2)
