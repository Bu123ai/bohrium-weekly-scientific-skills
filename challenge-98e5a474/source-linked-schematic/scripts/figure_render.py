"""Deterministic, editable SVG renderer for evidence-linked node/edge figures.

The agent must first build a real source-grounded figure_spec.json. This renderer
does not infer biological facts or substitute for a chart built from numeric data.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from figure_qc import audit

SVG = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG)


def tag(parent, name, attrs=None, value=None):
    node = ET.SubElement(parent, '{%s}%s' % (SVG, name), attrs or {})
    if value is not None:
        node.text = str(value)
    return node


def safe_id(value):
    return re.sub(r'[^A-Za-z0-9_.-]', '_', str(value))


def render(spec: dict, output: Path) -> dict:
    report = audit(spec)
    if not report['ok']:
        raise ValueError('; '.join(report['errors']))
    entities, edges = spec['entities'], spec['edges']
    width = max(900, int(spec.get('width', 1200)))
    height = max(600, int(spec.get('height', 760)))
    title = spec.get('title', 'Source-linked scientific figure')
    svg = ET.Element('{%s}svg' % SVG, {'width': str(width), 'height': str(height),
                                         'viewBox': f'0 0 {width} {height}', 'role': 'img'})
    tag(svg, 'title', value=title)
    desc = tag(svg, 'desc', value='Editable source-linked scientific diagram; inspect figure_spec.json for provenance.')
    defs = tag(svg, 'defs')
    for marker, path in [('arrow', 'M 0 0 L 12 5 L 0 10 z'),
                         ('inhibit', 'M 2 0 L 2 10')]:
        m = tag(defs, 'marker', {'id': marker, 'viewBox': '0 0 12 10',
                                  'refX': '10' if marker == 'arrow' else '2',
                                  'refY': '5', 'markerWidth': '10', 'markerHeight': '10',
                                  'orient': 'auto-start-reverse'})
        tag(m, 'path', {'d': path, 'fill': '#374151' if marker == 'arrow' else 'none',
                        'stroke': '#374151', 'stroke-width': '2'})
    tag(svg, 'rect', {'width': str(width), 'height': str(height), 'fill': '#ffffff'})
    tag(svg, 'text', {'x': '48', 'y': '58', 'font-size': '28', 'font-weight': '700',
                      'fill': '#102a43', 'font-family': 'Arial, Noto Sans CJK SC, sans-serif'}, title)
    compartments = list(dict.fromkeys(str(e.get('compartment', 'unspecified')) for e in entities))
    ncol = max(1, math.ceil(math.sqrt(len(compartments))))
    nrow = math.ceil(len(compartments) / ncol)
    body_y, body_h = 100, height - 210
    cell_w, cell_h = (width - 96) / ncol, body_h / nrow
    groups = tag(svg, 'g', {'id': 'compartments'})
    positions = {}
    for ci, compartment in enumerate(compartments):
        cx, cy = 48 + ci % ncol * cell_w, body_y + ci // ncol * cell_h
        g = tag(groups, 'g', {'id': 'compartment-' + safe_id(compartment)})
        tag(g, 'rect', {'x': str(cx + 4), 'y': str(cy + 4), 'width': str(cell_w - 12),
                        'height': str(cell_h - 12), 'rx': '18', 'fill': '#f7fafc',
                        'stroke': '#cbd5e1', 'stroke-width': '2'})
        tag(g, 'text', {'x': str(cx + 20), 'y': str(cy + 36), 'font-size': '17',
                        'font-weight': '600', 'fill': '#334155'}, compartment)
        members = [e for e in entities if str(e.get('compartment', 'unspecified')) == compartment]
        cols = max(1, math.ceil(math.sqrt(len(members) * 1.5)))
        rows = max(1, math.ceil(len(members) / cols))
        for i, entity in enumerate(members):
            x = cx + (i % cols + .5) * cell_w / cols
            y = cy + 65 + (i // cols + .5) * (cell_h - 90) / rows
            positions[entity['id']] = (x, y)
    edge_layer = tag(svg, 'g', {'id': 'relations', 'fill': 'none', 'stroke': '#374151', 'stroke-width': '2.5'})
    for edge in edges:
        x1, y1 = positions[edge['from']]
        x2, y2 = positions[edge['to']]
        dx, dy = x2 - x1, y2 - y1
        length = max(1, math.hypot(dx, dy))
        ux, uy = dx / length, dy / length
        start = (x1 + ux * 70, y1 + uy * 29)
        end = (x2 - ux * 70, y2 - uy * 29)
        relation = str(edge['type']).lower()
        direction = edge.get('direction', 'unknown')
        if direction == 'reverse':
            start, end = end, start
        attrs = {'id': 'edge-' + safe_id(edge['id']), 'x1': f'{start[0]:.1f}', 'y1': f'{start[1]:.1f}',
                 'x2': f'{end[0]:.1f}', 'y2': f'{end[1]:.1f}', 'data-source': str(edge.get('source', ''))}
        if direction in ('unknown', 'undirected') or relation in ('association', 'binding'):
            attrs['stroke-dasharray'] = '7 5' if direction == 'unknown' else 'none'
        elif relation in ('inhibition', 'inhibits', 'repression'):
            attrs['marker-end'] = 'url(#inhibit)'
        else:
            attrs['marker-end'] = 'url(#arrow)'
        if direction == 'bidirectional' and 'marker-end' in attrs:
            attrs['marker-start'] = attrs['marker-end']
        if edge['from'] == edge['to']:
            for key in ('x1', 'y1', 'x2', 'y2'):
                del attrs[key]
            attrs['d'] = f'M {x1-32} {y1-29} C {x1-88} {y1-95}, {x1+88} {y1-95}, {x1+32} {y1-29}'
            tag(edge_layer, 'path', attrs)
        else:
            tag(edge_layer, 'line', attrs)
        if edge.get('label'):
            tag(edge_layer, 'text', {'x': f'{(x1+x2)/2:.1f}', 'y': f'{(y1+y2)/2-9:.1f}',
                                      'font-size': '13', 'text-anchor': 'middle', 'fill': '#334155',
                                      'stroke': 'none'}, edge['label'])
    entity_layer = tag(svg, 'g', {'id': 'entities'})
    for entity in entities:
        x, y = positions[entity['id']]
        g = tag(entity_layer, 'g', {'id': 'entity-' + safe_id(entity['id']),
                                     'data-source': str(entity.get('source', ''))})
        tag(g, 'rect', {'x': f'{x-69:.1f}', 'y': f'{y-28:.1f}', 'width': '138', 'height': '56',
                        'rx': '12', 'fill': '#dbeafe', 'stroke': '#2563eb', 'stroke-width': '2'})
        label = str(entity['label'])
        tag(g, 'text', {'x': f'{x:.1f}', 'y': f'{y+5:.1f}', 'text-anchor': 'middle',
                        'font-size': '15' if len(label) < 17 else '12', 'fill': '#102a43',
                        'font-family': 'Arial, Noto Sans CJK SC, sans-serif'}, label)
    legend = tag(svg, 'g', {'id': 'legend'})
    for i, item in enumerate(spec.get('legend', [])):
        x, y = 50 + (i % 4) * ((width - 100) / 4), height - 85 + (i // 4) * 24
        tag(legend, 'text', {'x': str(x), 'y': str(y), 'font-size': '13', 'fill': '#334155'},
            f"{item.get('type', '')}: {item.get('label', '')}")
    output.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(svg).write(output, encoding='utf-8', xml_declaration=True)
    return {'svg': str(output), 'entities': len(entities), 'edges': len(edges), 'compartments': compartments}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('spec', type=Path)
    parser.add_argument('svg', type=Path)
    args = parser.parse_args()
    print(json.dumps(render(json.loads(args.spec.read_text(encoding='utf-8')), args.svg), ensure_ascii=False))
