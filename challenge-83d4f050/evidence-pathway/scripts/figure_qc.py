"""Structural preflight for a source-linked figure specification.

Scientific interpretation still requires review of the real source material.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def audit(spec: dict) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    entities = spec.get('entities', [])
    edges = spec.get('edges', [])
    legend = spec.get('legend', [])
    if not isinstance(entities, list) or not isinstance(edges, list):
        return {'ok': False, 'errors': ['entities and edges must be arrays'], 'warnings': []}
    ids = [x.get('id') for x in entities if isinstance(x, dict)]
    if len(ids) != len(entities) or any(not isinstance(i, str) or not i for i in ids):
        errors.append('every entity needs a nonempty string id')
    if len(set(ids)) != len(ids):
        errors.append('duplicate entity id')
    entity_ids = set(ids)
    for i, entity in enumerate(entities):
        if not isinstance(entity, dict):
            continue
        if not entity.get('label'):
            errors.append(f'entity {i} has no label')
        if not entity.get('source') and not entity.get('uncertainty'):
            errors.append(f'entity {entity.get("id", i)} has neither source nor uncertainty')
    edge_ids = []
    edge_types = set()
    for i, edge in enumerate(edges):
        if not isinstance(edge, dict):
            errors.append(f'edge {i} is not an object')
            continue
        edge_ids.append(edge.get('id'))
        if edge.get('from') not in entity_ids or edge.get('to') not in entity_ids:
            errors.append(f'edge {edge.get("id", i)} has a dangling endpoint')
        if edge.get('direction') not in ('forward', 'reverse', 'bidirectional', 'undirected', 'unknown'):
            errors.append(f'edge {edge.get("id", i)} has invalid direction')
        if not edge.get('source') and not edge.get('uncertainty'):
            errors.append(f'edge {edge.get("id", i)} has neither source nor uncertainty')
        if edge.get('type'):
            edge_types.add(edge['type'])
        else:
            errors.append(f'edge {edge.get("id", i)} has no type')
    if len(set(edge_ids)) != len(edge_ids):
        errors.append('duplicate edge id')
    legend_types = {x.get('type') for x in legend if isinstance(x, dict)} if isinstance(legend, list) else set()
    for missing in sorted(edge_types - legend_types):
        warnings.append(f'edge type lacks legend item: {missing}')
    if not spec.get('source_version'):
        warnings.append('source_version absent')
    return {'ok': not errors, 'errors': errors, 'warnings': warnings,
            'counts': {'entities': len(entities), 'edges': len(edges), 'legend': len(legend) if isinstance(legend, list) else 0}}


if __name__ == '__main__':
    path = Path(sys.argv[1])
    report = audit(json.loads(path.read_text(encoding='utf-8')))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if report['ok'] else 2)
