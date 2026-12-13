"""Edit specific native shapes or attach genuine template masters to source slides."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath

from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT, RELATIONSHIP_TARGET_MODE as RTM
from pptx.opc.package import _Relationship
from pptx.opc.packuri import PackURI


def import_part(part, package, used, imported):
    if part in imported:
        return imported[part]
    name = PurePosixPath(str(part.partname))
    number = 1
    while name in used:
        name = name.with_name(f'{name.stem}_import{number}{name.suffix}')
        number += 1
    used.add(name)
    uri = PackURI(str(name))
    copy = type(part).load(uri, part.content_type, package, part.blob)
    imported[part] = copy
    for rel in part.rels.values():
        target = rel.target_ref if rel.is_external else import_part(rel.target_part, package, used, imported)
        mode = RTM.EXTERNAL if rel.is_external else RTM.INTERNAL
        copy.rels._rels[rel.rId] = _Relationship(uri.baseURI, rel.rId, rel.reltype, mode, target)
    return copy


def run(source, output, plan, template=None):
    prs = Presentation(source)
    changes = []
    if template:
        target = Presentation(template)
        if (prs.slide_width, prs.slide_height) != (target.slide_width, target.slide_height):
            raise ValueError('Different slide sizes: reflow manually before invoking this layout migration.')
        layouts = plan.get('layouts', [])
        if len(layouts) != len(prs.slides):
            raise ValueError('Specify one target layout per source slide.')
        available = [layout for master in target.slide_masters for layout in master.slide_layouts]
        used = {PurePosixPath(str(p.partname)) for p in prs.part.package.iter_parts()}
        imported = {}
        masters = set()
        for number, (slide, name) in enumerate(zip(prs.slides, layouts), 1):
            candidates = [layout for layout in available if layout.name == name]
            if len(candidates) != 1:
                raise ValueError(f'Slide {number}: target layout name must be unique: {name}')
            layout = candidates[0]
            expected = {ph.placeholder_format.idx: ph.placeholder_format.type for ph in layout.placeholders}
            for ph in slide.placeholders:
                fmt = ph.placeholder_format
                if expected.get(fmt.idx) != fmt.type:
                    raise ValueError(f'Slide {number}: placeholder {fmt.idx} is incompatible with {name}')
            before = slide.slide_layout.name
            new = import_part(layout.part, prs.part.package, used, imported)
            master = new.part_related_by(RT.SLIDE_MASTER)
            if master not in masters:
                masters.add(master)
                rid = prs.part.relate_to(master, RT.SLIDE_MASTER)
                ids = prs._element.get_or_add_sldMasterIdLst()
                entry = ids._add_sldMasterId(rId=rid)
                entry.set('id', str(max([2147483647, *(int(e.get('id')) for e in ids if e.get('id'))])+1))
            old = next(rel.rId for rel in slide.part.rels.values() if rel.reltype == RT.SLIDE_LAYOUT)
            slide.part.rels.pop(old)
            slide.part.relate_to(new, RT.SLIDE_LAYOUT)
            changes.append({'slide': number, 'old_layout': before, 'new_layout': name})
    for edit in plan.get('text_edits', []):
        number = int(edit['slide'])
        if not 1 <= number <= len(prs.slides):
            raise ValueError(f'Invalid slide number: {number}')
        shape = next(s for s in prs.slides[number-1].shapes if s.shape_id == int(edit['shape_id']))
        matches = [run for p in shape.text_frame.paragraphs for run in p.runs if edit['before'] in run.text]
        if len(matches) != 1 or matches[0].text.count(edit['before']) != 1 or not edit.get('source'):
            raise ValueError('Text edit requires a unique single-run match and a source.')
        matches[0].text = matches[0].text.replace(edit['before'], edit['after'], 1)
        changes.append(edit)
    if not changes:
        raise ValueError('No changes requested.')
    if Path(source).resolve() == Path(output).resolve():
        raise ValueError('Choose a separate output path for the revised deck.')
    prs.save(output)
    return changes


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source')
    parser.add_argument('plan', type=Path)
    parser.add_argument('output')
    parser.add_argument('--template')
    args = parser.parse_args()
    changes = run(args.source, args.output, json.loads(args.plan.read_text(encoding='utf-8')), args.template)
    print(json.dumps(changes, ensure_ascii=False, indent=2))
