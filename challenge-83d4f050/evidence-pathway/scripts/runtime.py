from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def load_case(input_dir: Path) -> dict:
    p = input_dir / 'case.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


def file_inventory(input_dir: Path) -> list[dict]:
    found = []
    for p in sorted(input_dir.rglob('*')):
        if not p.is_file() or p.name == 'case.json':
            continue
        found.append({'path': str(p), 'relative_path': str(p.relative_to(input_dir)), 'bytes': p.stat().st_size})
    return found


def read_source(path: Path) -> str:
    if path.suffix.lower() == '.pdf':
        import subprocess
        try:
            result = subprocess.run(['pdftotext', '-layout', str(path), '-'], capture_output=True, text=True)
            return result.stdout if result.returncode == 0 else ''
        except (FileNotFoundError, OSError):
            return ''
    if path.suffix.lower() == '.docx':
        from zipfile import ZipFile
        from xml.etree import ElementTree as ET
        try:
            with ZipFile(path) as z:
                root = ET.fromstring(z.read('word/document.xml'))
            ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
            return '\n'.join(''.join(t.text or '' for t in para.iter(ns + 't')) for para in root.iter(ns + 'p'))
        except (OSError, KeyError, ET.ParseError):
            return ''
    if path.suffix.lower() in {'.txt', '.md', '.tex', '.csv', '.tsv', '.json', '.xml', '.html', '.bib', '.ris'}:
        return path.read_text(encoding='utf-8', errors='replace')
    return ''


def records(input_dir: Path) -> list[dict]:
    output = []
    for item in file_inventory(input_dir):
        p = Path(item['path'])
        if p.name == 'task.md':
            continue
        raw = read_source(p)
        if not raw:
            output.append({**item, 'status': 'unreadable', 'text': ''})
            continue
        pages = raw.split('\f') if p.suffix.lower() == '.pdf' else [raw]
        for page_number, page in enumerate(pages, 1):
            for paragraph_number, paragraph in enumerate(re.split(r'\n\s*\n', page), 1):
                text = paragraph.strip()
                if text:
                    output.append({'path': item['relative_path'], 'page': page_number, 'paragraph': paragraph_number,
                                   'text': text, 'locator': f"{item['relative_path']}#page={page_number}&paragraph={paragraph_number}"})
    return output


def init(input_dir: Path, work_dir: Path, output_dir: Path) -> None:
    work_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    case = load_case(input_dir)
    inventory = file_inventory(input_dir)
    contract = case.get('output_contract', {})
    result = dict(contract) if isinstance(contract, dict) else {'output_contract': contract}
    result.update({'case_id': case.get('case_id'), 'status': 'partial', 'sources': [],
                   'uncertainties': ['Analysis and target artifact are still in progress.'],
                   'limits': ['Only input inventory and source extraction have been completed.']})
    (output_dir / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    (work_dir / 'inventory.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding='utf-8')
    extracted = records(input_dir)
    (work_dir / 'source_records.json').write_text(json.dumps(extracted, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'case_id': case.get('case_id'), 'input_files': len(inventory), 'source_records': len(extracted)}))


def finish(input_dir: Path, output_dir: Path, data_path: Path) -> None:
    case = load_case(input_dir)
    contract = case.get('output_contract', {})
    data = json.loads(data_path.read_text(encoding='utf-8'))
    result = dict(contract) if isinstance(contract, dict) else {'output_contract': contract}
    result.update(data)
    result['case_id'] = case.get('case_id')
    if not result.get('status'):
        result['status'] = 'partial'
    for key in ('sources', 'uncertainties', 'limits'):
        result.setdefault(key, [])
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    check(input_dir, output_dir)


def check(input_dir: Path, output_dir: Path) -> None:
    case = load_case(input_dir)
    result = json.loads((output_dir / 'result.json').read_text(encoding='utf-8'))
    problems = []
    if result.get('case_id') != case.get('case_id'):
        problems.append('case_id mismatch')
    contract = case.get('output_contract', {})
    if isinstance(contract, dict):
        problems += [f'missing output_contract field: {k}' for k in contract if k not in result]
        if result.get('status') == 'success':
            for key, schema in contract.items():
                value = result.get(key)
                if value is None or (schema not in ({}, []) and value == schema) or (isinstance(value, str) and not value.strip()):
                    problems.append(f'unfilled output_contract field: {key}')
                elif isinstance(schema, list) and not isinstance(value, list):
                    problems.append(f'wrong type for output_contract field: {key}')
                elif isinstance(schema, dict) and not isinstance(value, dict):
                    problems.append(f'wrong type for output_contract field: {key}')
    if result.get('status') not in {'success', 'partial', 'unable_to_determine', 'failed', 'refused'}:
        problems.append('invalid status')
    if result.get('status') == 'partial' and not result.get('limits'):
        problems.append('partial result must state limits')
    print(json.dumps({'ok': not problems, 'problems': problems}, ensure_ascii=False))
    if problems:
        raise SystemExit(2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['init', 'finish', 'check'])
    parser.add_argument('--input', type=Path, default=Path('/input'))
    parser.add_argument('--work', type=Path, default=Path('/app/work'))
    parser.add_argument('--output', type=Path, default=Path('/app/output'))
    parser.add_argument('--data', type=Path, default=Path('/app/work/result-data.json'))
    args = parser.parse_args()
    if args.command == 'init':
        init(args.input, args.work, args.output)
    elif args.command == 'finish':
        finish(args.input, args.output, args.data)
    else:
        check(args.input, args.output)


if __name__ == '__main__':
    main()
