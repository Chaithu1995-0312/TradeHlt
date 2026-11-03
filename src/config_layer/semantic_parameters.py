"""Typed, versioned policy roles for FM-184..235; values never certify safety/edge."""
from __future__ import annotations

import json
import math
from functools import lru_cache
from numbers import Real
from pathlib import Path

_PATH = Path(__file__).resolve().parents[2] / 'configs/formulas/decision_parameter_contracts.json'


@lru_cache(maxsize=1)
def contracts():
    return json.loads(_PATH.read_text(encoding='utf-8'))


def validate_values(values: dict, *, complete: bool = True) -> None:
    declaration = contracts()
    specs = declaration['parameters']
    if complete and set(values) != set(specs):
        raise ValueError('all 52 named parameter roles are required')
    for name, value in values.items():
        if name not in specs:
            raise ValueError(f'unknown parameter role: {name}')
        domain = specs[name]['domain']
        if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
            raise ValueError(f'{name}: finite numeric value required')
        if domain['type'] == 'integer' and float(value) != int(value):
            raise ValueError(f'{name}: integral count required')
        lo, hi = domain['lower'], domain['upper']
        if value < lo or value == lo and not domain['lower_inclusive']:
            raise ValueError(f'{name}: lower domain boundary violated')
        if hi is not None and (value > hi or value == hi and not domain['upper_inclusive']):
            raise ValueError(f'{name}: upper domain boundary violated')
    for lo, hi in declaration['constraints']['ordered_pairs']:
        if lo in values and hi in values and values[lo] >= values[hi]:
            raise ValueError(f'{lo} must be below {hi}')
    for group in declaration['constraints']['normalized_groups']:
        if all(name in values for name in group) and not math.isclose(sum(values[name] for name in group), 1.):
            raise ValueError(f'weights must sum to one: {group}')


def policy(name: str) -> float:
    """Exact versioned value of a formerly literal policy role (no inferred units)."""
    declaration = contracts()
    if name in declaration['additional_policy']:
        return declaration['additional_policy'][name]
    spec = declaration['parameters'][name]
    if spec['lifecycle'].startswith('RETIRED'):
        raise ValueError(f'{name}: retired policy has no current economic authority')
    if spec['config_binding']:
        from config_layer.strict_config import tunables
        section, key = spec['config_binding']
        value = tunables(section, (key,), consumer='FM semantic parameter binding')[key]
    else:
        value = spec['declared_value']
    validate_values({name: value}, complete=False)
    return value


def validate_bound_values(section: str, values: dict) -> None:
    """Validate actual instance inputs against their exact declared parameter roles."""
    selected = {name: values[spec['config_binding'][1]]
                for name,spec in contracts()['parameters'].items()
                if spec['config_binding'] and spec['config_binding'][0] == section
                and spec['config_binding'][1] in values
                and not spec['lifecycle'].startswith('RETIRED')}
    validate_values(selected, complete=False)
