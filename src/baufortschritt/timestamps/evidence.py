"""Explicit local evidence serialization; never general logging or automatic upload."""

from dataclasses import asdict
from datetime import date
from decimal import Decimal
from fractions import Fraction
import json


def _value(value):
    if isinstance(value,date): return value.isoformat()
    if isinstance(value,Decimal): return str(value)
    if isinstance(value,Fraction): return {'numerator':value.numerator,'denominator':value.denominator}
    raise TypeError('Unsupported evidence value')


def evidence_json(evidence) -> str:
    return json.dumps(asdict(evidence),default=_value,sort_keys=True,ensure_ascii=False,allow_nan=False)
