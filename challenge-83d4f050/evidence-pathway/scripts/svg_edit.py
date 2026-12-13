"""Apply explicit edits to an existing SVG while preserving untouched element subtrees."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from lxml import etree


def patch(source, edit_list, output):
    if source.resolve() == output.resolve():
        raise ValueError('Provide a separate output path.')
    parser = etree.XMLParser(resolve_entities=False, no_network=True, remove_blank_text=False)
    document = etree.parse(str(source), parser)
    changes = []
    for edit in edit_list:
        matches = document.xpath('//*[@id=$id]',id=edit['id'])
        if len(matches) != 1 or not edit.get('source'):
            raise ValueError(f'Edit needs one stable object ID and a source: {edit}')
        node = matches[0]
        attribute = edit.get('attribute')
        if attribute and attribute not in {'fill','stroke','stroke-width','marker-start','marker-end','d','x','y'}:
            raise ValueError(f'Unsupported attribute: {attribute}')
        if not attribute and (len(node) or etree.QName(node).localname not in {'text','tspan'}):
            raise ValueError('Select a leaf text/tspan ID for text replacement.')
        actual = node.get(attribute) if attribute else node.text
        if actual != edit['before']:
            raise ValueError(f'Existing value does not match the edit for {edit["id"]}.')
        if attribute:
            node.set(attribute, edit['after'])
        else:
            node.text = edit['after']
        changes.append(edit)
    if not changes:
        raise ValueError('No source edits requested.')
    output.parent.mkdir(parents=True, exist_ok=True)
    document.write(str(output), encoding='utf-8', xml_declaration=True)
    return {'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'output_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'changes':changes}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('edits',type=Path)
    p.add_argument('output',type=Path)
    a = p.parse_args()
    print(json.dumps(patch(a.source,json.loads(a.edits.read_text(encoding='utf-8')),a.output),ensure_ascii=False,indent=2))
