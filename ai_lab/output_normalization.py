"""Offline synthetic tool-result boundary; no SDK or authorization hooks."""
import json


class InvalidOutput(ValueError):
    """Safe error without raw tool data."""


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidOutput('invalid tool output')
        result[key] = value
    return result


def normalize_output(raw: str) -> dict:
    """Accept only a bounded synthetic lookup result; omit sensitive fields."""
    if type(raw) is not str or len(raw) > 16384:
        raise InvalidOutput('invalid tool output')
    try:
        obj = json.loads(raw, object_pairs_hook=_pairs)
    except (ValueError, RecursionError):
        raise InvalidOutput('invalid tool output') from None
    if type(obj) is not dict or not {'status', 'count'} <= obj.keys():
        raise InvalidOutput('invalid tool output')
    if obj.keys() - {'status', 'count', 'token', 'email'}:
        raise InvalidOutput('invalid tool output')
    if type(obj['status']) is not str or obj['status'] not in ('ok', 'not_found'):
        raise InvalidOutput('invalid tool output')
    if type(obj['count']) is not int or not 0 <= obj['count'] <= 10000:
        raise InvalidOutput('invalid tool output')
    if obj['status'] == 'not_found' and obj['count'] != 0:
        raise InvalidOutput('invalid tool output')
    if any(type(obj[k]) is not str for k in ('token', 'email') if k in obj):
        raise InvalidOutput('invalid tool output')
    return {'status': obj['status'], 'count': obj['count']}
