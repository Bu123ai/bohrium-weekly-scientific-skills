"""Check figure/page claims against source excerpts extracted from real input files."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def norm(text: str) -> str:
    return re.sub(r'\s+', ' ', str(text)).strip().casefold()


def audit(claims: list[dict], records: list[dict]) -> dict:
    by_locator = {r.get('locator'): r for r in records if r.get('locator')}
    errors = []
    for i, claim in enumerate(claims, 1):
        loc = claim.get('locator')
        quote = claim.get('quote')
        if not claim.get('claim'):
            errors.append(f'claim {i}: empty claim')
        if not loc or loc not in by_locator:
            errors.append(f'claim {i}: source locator absent from actual extracted records')
            continue
        if not quote or norm(quote) not in norm(by_locator[loc].get('text', '')):
            errors.append(f'claim {i}: exact source excerpt not found at locator')
        if claim.get('interpretation') and not claim.get('confidence'):
            errors.append(f'claim {i}: interpretation lacks confidence statement')
    return {'ok': not errors, 'errors': errors, 'claims': len(claims)}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('claims', type=Path)
    p.add_argument('source_records', type=Path)
    a = p.parse_args()
    report = audit(json.loads(a.claims.read_text(encoding='utf-8')),
                   json.loads(a.source_records.read_text(encoding='utf-8')))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report['ok'] else 2)
