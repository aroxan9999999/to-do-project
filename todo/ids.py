import threading
import time
from django.conf import settings

_EPOCH_MS = int(time.mktime((2020,1,1,0,0,0,0,0,-1))) * 1000  # 2020-01-01 UTC
_NODE_ID_BITS = 10
_SEQ_BITS = 12

_MAX_NODE_ID = (1 << _NODE_ID_BITS) - 1
_MAX_SEQ = (1 << _SEQ_BITS) - 1

_NODE_ID = getattr(settings, "SNOWFLAKE_NODE_ID", 1)
if not (0 <= _NODE_ID <= _MAX_NODE_ID):
    raise ValueError("SNOWFLAKE_NODE_ID must be in [0, 1023]")

_lock = threading.Lock()
_last_ts = -1
_seq = 0

def _timestamp_ms() -> int:
    return int(time.time() * 1000)

def next_id() -> int:
    global _last_ts, _seq
    with _lock:
        ts = _timestamp_ms()
        if ts < _last_ts:
            ts = _last_ts
        if ts == _last_ts:
            _seq = (_seq + 1) & _MAX_SEQ
            if _seq == 0:
                while ts <= _last_ts:
                    ts = _timestamp_ms()
        else:
            _seq = 0
        _last_ts = ts

        timestamp_part = (ts - _EPOCH_MS) << (_NODE_ID_BITS + _SEQ_BITS)
        node_part = (_NODE_ID & _MAX_NODE_ID) << _SEQ_BITS
        return timestamp_part | node_part | _seq
