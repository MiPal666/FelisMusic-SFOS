"""Bounded artist-read diagnostics, without response bodies or exception text."""
from contextlib import contextmanager
import json
import re
import sys


def record(phase, **fields):
    safe = {}
    for key in ('artist_id', 'kind', 'category', 'order', 'section', 'error_type', 'origin', 'caller', 'missing_key'):
        value = fields.get(key)
        if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:-]{1,180}', value):
            safe[key] = value
    path = fields.get('lookup_path')
    if (isinstance(path, list) and 0 < len(path) <= 32 and all(
            (isinstance(item, str) and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,79}', item))
            or (type(item) is int and 0 <= item <= 10000) for item in path)):
        safe['lookup_path'] = path
    for key in ('page', 'count', 'total'):
        value = fields.get(key)
        if type(value) is int and value >= 0:
            safe[key] = value
    for key in ('more', 'has_error', 'has_context', 'has_continuation_contents', 'has_expected_shelf', 'has_actions'):
        if type(fields.get(key)) is bool:
            safe[key] = fields[key]
    print('FelisMusic Artist ' + phase + ' ' + json.dumps(safe, sort_keys=True),
          file=sys.stderr, flush=True)


def failure_details(error):
    """Read locations and nav's key path only, never its root/exception text."""
    trace, origin, caller = error.__traceback__, '', ''
    details = {}
    while trace is not None:
        frame = trace.tb_frame
        module, function = frame.f_globals.get('__name__', ''), frame.f_code.co_name
        caller, origin = origin, '{}.{}:{}'.format(module, function, trace.tb_lineno)
        if module == 'ytmusicapi.navigation' and function == 'nav':
            # These are schema keys used by the parser, not returned values.
            details['lookup_path'] = frame.f_locals.get('items')
            missing = frame.f_locals.get('k')
            if isinstance(missing, str):
                details['missing_key'] = missing
        trace = trace.tb_next
    return dict(details, origin=origin, caller=caller)


@contextmanager
def stage(name, **fields):
    record(name + '.begin', **fields)
    try:
        yield
    except Exception as error:
        from .browsing import BrowseCancelled
        if isinstance(error, BrowseCancelled):
            record(name + '.cancelled', **fields)
        else:
            details = failure_details(error)
            record(name + '.failed', error_type=type(error).__name__, **details, **fields)
        raise
    else:
        record(name + '.ready', **fields)
