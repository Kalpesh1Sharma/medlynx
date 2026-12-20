"""Optional local timing only. No arguments, return values or exception text captured."""

from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from functools import wraps
from time import perf_counter

_capture = ContextVar("timings", default=None)


@contextmanager
def measure():
    events = []
    token = _capture.set(events)
    try:
        yield events
    finally:
        _capture.reset(token)


def timed(name):
    def decorate(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            events = _capture.get()
            if events is None:
                return fn(*args, **kwargs)
            start = perf_counter()
            event = {"name": name, "start_time": datetime.now(UTC).isoformat()}
            events.append(event)
            try:
                return fn(*args, **kwargs)
            finally:
                event["end_time"] = datetime.now(UTC).isoformat()
                event["ms"] = round(1000 * (perf_counter() - start), 2)

        return wrapper

    return decorate
