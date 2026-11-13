"""Small Cast diagnostic records containing only explicitly allowed fields.

Never log exception messages, receiver names/addresses, media URLs, cookies or
request payloads. Records can be copied from the phone terminal safely.
"""
import json
import sys

_ALLOWED = frozenset((
    'error_type', 'acknowledged', 'accepted', 'response_type', 'content_matches',
    'has_session', 'player_state', 'idle_reason', 'direct', 'cancelled',
))


def record(phase, **fields):
    safe = {key: value for key, value in fields.items() if key in _ALLOWED}
    print('FelisMusic Cast ' + phase + ' ' + json.dumps(safe, sort_keys=True),
          file=sys.stderr, flush=True)
