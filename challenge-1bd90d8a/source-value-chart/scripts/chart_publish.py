"""Plot source table data with editable SVG and a per-glyph provenance map."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt


def table(path, spec):
    if path.suffix.lower() == '.xlsx':
        from openpyxl import load_workbook
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            sheet = workbook[spec['sheet']]
            return list(sheet.values)
        finally:
            workbook.close()
    if path.suffix.lower() not in {'.csv', '.tsv'}:
        raise ValueError('Supported source formats: CSV, TSV, XLSX')
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.reader(stream, delimiter='\t' if path.suffix.lower() == '.tsv' else ','))


def render(path, spec, out):
    rows = table(path, spec)
    header_row = int(spec.get('header_row', 1))
    headers = rows[header_row-1]
    selected = spec.get('rows', list(range(header_row+1, len(rows)+1)))
    if not selected or len(set(selected)) != len(selected):
        raise ValueError('Select distinct source rows.')
    if any(i <= header_row or i > len(rows) for i in selected):
        raise ValueError('Source row is out of range.')

    def cell(i, column):
        if headers.count(column) != 1:
            raise ValueError(f'Column must be unique: {column}')
        j = headers.index(column)
        return rows[i-1][j], {'row': i, 'column': j+1, 'header': column}

    def number(i, column):
        value, locator = cell(i, column)
        if value in ('', None):
            return math.nan, locator
        result = float(value)
        if not math.isfinite(result):
            raise ValueError(f'Nonfinite value at {locator}')
        return result, locator

    kind = spec['kind']
    if kind not in {'bar','line','scatter'}:
        raise ValueError(f'Unsupported chart geometry: {kind}')
    series = spec['series']
    if not series or len({s['label'] for s in series}) != len(series):
        raise ValueError('Provide unique series names.')
    mpl.rcParams.update({'svg.fonttype':'none', 'pdf.fonttype':42, 'svg.hashsalt':'source-map',
                         'font.family':spec.get('font_family','DejaVu Sans')})
    dpi = int(spec.get('dpi',300))
    if dpi < 72 or dpi > 1200:
        raise ValueError('DPI outside supported range.')
    fig, ax = plt.subplots(figsize=spec.get('figsize',[7.2,4.5]), layout='constrained')
    ax.set(xlabel=spec['x_label'], ylabel=spec['y_label'], title=spec.get('title',''))
    ax.spines[['top','right']].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=.22)
    colors = ['#0072B2','#D55E00','#009E73','#CC79A7','#56B4E9','#E69F00']
    categorical = spec.get('categorical',kind=='bar')
    if kind=='bar' and not categorical:
        raise ValueError('Bar chart requires categorical x.')
    xs = [cell(i,spec['x_column'])[0] if categorical else number(i,spec['x_column'])[0] for i in selected]
    if any(x is None or x == '' or (isinstance(x,float) and not math.isfinite(x)) for x in xs):
        raise ValueError('Missing x value. Resolve row selection explicitly.')
    positions = list(range(len(xs))) if categorical else xs
    if categorical:
        ax.set_xticks(positions, xs, rotation=spec.get('label_rotation',0))
    mapping = []
    for si, item in enumerate(series):
        color = colors[si % len(colors)]
        values, errors, records = [], [], []
        for row, x in zip(selected,xs):
            y, y_locator = number(row,item['y_column'])
            error, error_cell = number(row,item['error_column']) if item.get('error_column') else (None,None)
            if error is not None and (not math.isfinite(error) or error < 0 or not item.get('error_meaning')):
                raise ValueError('Error bars require nonnegative source values and an explicit meaning.')
            gid = f'series-{si+1}-row-{row}'
            records.append({'id':gid, 'series':item['label'], 'x':x, 'x_cell':cell(row,spec['x_column'])[1],
                            'y':None if math.isnan(y) else y, 'y_cell':y_locator, 'error':error,
                            'error_cell':error_cell, 'error_meaning':item.get('error_meaning')})
            values.append(y)
            errors.append(error)
        if all(math.isnan(v) for v in values):
            raise ValueError(f'No numeric values for {item["label"]}')
        offset = (si-(len(series)-1)/2)*.78/len(series) if kind=='bar' else 0
        marker = ('o','s','^','D','v','P')[si%6]
        if kind=='line':
            line, = ax.plot(positions,values,color=color,linewidth=1.5,zorder=2)
            line.set_gid(f'line-{si+1}')
        first_visible = next(j for j, value in enumerate(values) if math.isfinite(value))
        for j,(x,y,err,record) in enumerate(zip(positions,values,errors,records)):
            mapping.append(record)
            if math.isnan(y):
                continue
            label = item['label'] if j==first_visible else '_nolegend_'
            if kind=='bar':
                glyph = ax.bar(x+offset,y,width=.74/len(series),label=label,color=color)[0]
            else:
                glyph = ax.scatter([x],[y],color=color,marker=marker,label=label,zorder=3)
            glyph.set_gid(record['id'])
            if err is not None:
                bar = ax.errorbar(x+offset,y,yerr=err,fmt='none',ecolor='#263238',capsize=3,zorder=4)
                for index, artist in enumerate((*bar.lines[1], *bar.lines[2])):
                    artist.set_gid(f'{record["id"]}-error-{index}')
    if len(series)>1 or spec.get('show_legend'):
        ax.legend(frameon=False)
    if spec.get('caption'):
        fig.supxlabel(spec['caption'], fontsize=8)
    out.mkdir(parents=True, exist_ok=True)
    for fmt in ['svg','pdf','png']:
        fig.savefig(out/f'chart.{fmt}',dpi=dpi)
    plt.close(fig)
    (out/'chart-map.json').write_text(json.dumps({
        'source':path.name,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'sheet':spec.get('sheet'),'kind':kind,'dpi':dpi,'matplotlib':mpl.__version__,
        'glyphs':mapping},ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('source', type=Path)
    p.add_argument('spec', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    render(a.source,json.loads(a.spec.read_text(encoding='utf-8')),a.output)
