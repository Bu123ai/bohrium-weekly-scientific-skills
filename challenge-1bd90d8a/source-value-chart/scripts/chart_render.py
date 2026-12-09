"""Render an editable SVG chart directly from a verified CSV column mapping.

No imputation, statistical testing, or numerical inference is performed.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from xml.etree import ElementTree as ET

SVG = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG)


def add(parent, name, attrs=None, value=None):
    el = ET.SubElement(parent, '{%s}%s' % (SVG, name), attrs or {})
    if value is not None:
        el.text = str(value)
    return el


def render(mapping: dict, csv_path: Path, svg_path: Path) -> dict:
    # Agent prepares mapping after reading actual source and requested encoding.
    x_col, series = mapping['x_column'], mapping['series']
    if not mapping.get('source') or not mapping.get('y_label') or not mapping.get('unit'):
        raise ValueError('source locator, y_label and unit are required')
    with csv_path.open(encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError('CSV has no data rows')
    values = []
    for s in series:
        if not s.get('column') or not s.get('label'):
            raise ValueError('each series needs column and label')
        values.append([float(r[s['column']]) for r in rows])
    low, high = min(min(v) for v in values), max(max(v) for v in values)
    low = min(0, low)
    if low == high:
        high = low + 1
    width, height = 1100, 700
    svg = ET.Element('{%s}svg' % SVG, {'width': str(width), 'height': str(height),
                                         'viewBox': f'0 0 {width} {height}'})
    add(svg, 'title', value=mapping.get('title', 'Source-linked data chart'))
    add(svg, 'rect', {'width': str(width), 'height': str(height), 'fill': 'white'})
    x0, y0, plot_w, plot_h = 105, 70, 790, 510
    def ypix(v):
        return y0 + plot_h * (high - v) / (high - low)
    add(svg, 'line', {'x1': str(x0), 'y1': str(y0), 'x2': str(x0), 'y2': str(y0+plot_h), 'stroke': '#334155'})
    add(svg, 'line', {'x1': str(x0), 'y1': str(y0+plot_h), 'x2': str(x0+plot_w), 'y2': str(y0+plot_h), 'stroke': '#334155'})
    for i in range(6):
        val = low + (high-low) * i / 5
        y = ypix(val)
        add(svg, 'line', {'x1': str(x0), 'y1': f'{y:.2f}', 'x2': str(x0+plot_w), 'y2': f'{y:.2f}',
                           'stroke': '#e2e8f0'})
        add(svg, 'text', {'x': str(x0-12), 'y': f'{y+5:.2f}', 'text-anchor': 'end',
                           'font-size': '15'}, f'{val:g}')
    colors = ['#2563eb', '#c2410c', '#059669', '#7c3aed', '#be123c', '#0f766e']
    group_w = plot_w / len(rows)
    bar_w = group_w * .7 / len(series)
    plot = add(svg, 'g', {'id': 'data-glyphs'})
    for ri, row in enumerate(rows):
        label = row[x_col]
        add(svg, 'text', {'x': f'{x0+(ri+.5)*group_w:.2f}', 'y': str(y0+plot_h+25),
                           'text-anchor': 'middle', 'font-size': '14'}, label)
        for si, s in enumerate(series):
            v = values[si][ri]
            x = x0 + (ri+.15)*group_w + si*bar_w
            top, bottom = min(ypix(v), ypix(0)), max(ypix(v), ypix(0))
            add(plot, 'rect', {'id': f'row-{ri+2}-series-{si+1}', 'x': f'{x:.2f}', 'y': f'{top:.2f}',
                               'width': f'{bar_w-2:.2f}', 'height': f'{max(1,bottom-top):.2f}',
                               'fill': colors[si % len(colors)], 'data-source-row': str(ri+2),
                               'data-source-column': s['column'], 'data-value': str(v)})
    add(svg, 'text', {'x': str(x0+plot_w/2), 'y': str(height-25), 'text-anchor': 'middle',
                       'font-size': '18'}, mapping.get('x_label', x_col))
    add(svg, 'text', {'x': '35', 'y': '35', 'font-size': '17'}, f"{mapping['y_label']} ({mapping['unit']})")
    legend = add(svg, 'g', {'id': 'legend'})
    for si, s in enumerate(series):
        y = 100 + si*32
        add(legend, 'rect', {'x': '925', 'y': str(y-14), 'width': '18', 'height': '18',
                             'fill': colors[si % len(colors)]})
        add(legend, 'text', {'x': '951', 'y': str(y), 'font-size': '15'}, s['label'])
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(svg).write(svg_path, encoding='utf-8', xml_declaration=True)
    return {'svg': str(svg_path), 'rows': len(rows), 'series': len(series),
            'mapping': [{'series': s['label'], 'column': s['column']} for s in series]}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mapping', type=Path)
    p.add_argument('csv', type=Path)
    p.add_argument('svg', type=Path)
    a = p.parse_args()
    print(json.dumps(render(json.loads(a.mapping.read_text(encoding='utf-8')), a.csv, a.svg), ensure_ascii=False))
