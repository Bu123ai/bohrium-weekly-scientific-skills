"""Build an editable, source-mapped talk from an agent-verified page plan.

Requires python-pptx. Never writes a scientific claim on its own; every claim
and visual is supplied by the case-specific agent after source inspection.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


def build(plan: dict, output: Path, template: Path | None = None) -> dict:
    slides = plan.get('slides', [])
    if not slides:
        raise ValueError('plan has no slides')
    if plan.get('max_slides') and len(slides) > int(plan['max_slides']):
        raise ValueError('plan exceeds stated slide limit')
    if plan.get('duration_minutes'):
        total = sum(float(s.get('minutes', 0)) for s in slides)
        if abs(total - float(plan['duration_minutes'])) > 0.5:
            raise ValueError('slide time does not match talk duration')
    prs = Presentation(str(template)) if template else Presentation()
    if template and plan.get('mode') == 'adapt':
        raise ValueError('template adaptation must preserve and edit the actual source deck; do not regenerate it')
    evidence = []
    for i, item in enumerate(slides, 1):
        if not item.get('claim') or not item.get('source'):
            raise ValueError(f'slide {i} lacks a claim or evidence locator')
        layout_name = item.get('layout')
        layout = next((x for x in prs.slide_layouts if x.name == layout_name), None)
        if layout is None:
            layout = prs.slide_layouts[6]
        slide = prs.slides.add_slide(layout)
        # Selectable, editable text. Use actual inherited layout when available.
        for shape in slide.placeholders:
            if shape.is_placeholder and shape.placeholder_format.idx == 0 and shape.has_text_frame:
                shape.text = str(item['claim'])
                break
        else:
            box = slide.shapes.add_textbox(Inches(.6), Inches(.35), prs.slide_width-Inches(1.2), Inches(.75))
            box.text_frame.text = str(item['claim'])
            p = box.text_frame.paragraphs[0]
            p.font.size = Pt(27)
            p.font.bold = True
            p.font.color.rgb = RGBColor(16, 42, 67)
        body = item.get('body', [])
        if isinstance(body, str):
            body = [body]
        if body:
            box = slide.shapes.add_textbox(Inches(.7), Inches(1.55), prs.slide_width-Inches(1.4), prs.slide_height-Inches(2.25))
            tf = box.text_frame
            tf.word_wrap = True
            for j, line in enumerate(body):
                p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
                p.text = str(line)
                p.font.size = Pt(21)
                p.space_after = Pt(15)
        if item.get('image'):
            image = Path(item['image'])
            if not image.is_file():
                raise FileNotFoundError(image)
            slide.shapes.add_picture(str(image), Inches(.7), Inches(2.2),
                                     width=prs.slide_width-Inches(1.4))
        if item.get('notes'):
            slide.notes_slide.notes_text_frame.text = str(item['notes'])
        evidence.append({'slide': i, 'claim': item['claim'], 'source': item['source'],
                         'layout': layout.name, 'minutes': item.get('minutes'),
                         'notes': bool(item.get('notes'))})
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output))
    evidence_path = output.with_name(output.stem + '-evidence.json')
    evidence_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
    return {'pptx': str(output), 'slides': len(slides), 'evidence_map': str(evidence_path)}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('plan', type=Path)
    p.add_argument('pptx', type=Path)
    p.add_argument('--template', type=Path)
    a = p.parse_args()
    print(json.dumps(build(json.loads(a.plan.read_text(encoding='utf-8')), a.pptx, a.template), ensure_ascii=False))
