from datetime import datetime
from typing import Any


def format_log(message: str, *args: Any, **kwargs: Any) -> str:
    parts = [message]

    if args:
        parts.append("args=" + ", ".join(str(a) for a in args))

    if kwargs:
        parts.append("kwargs=" + ", ".join(f"{k}={v}" for k, v in kwargs.items()))

    ts = datetime.now().strftime("%H:%M:%S")
    return f"[{ts}] " + " | ".join(parts)
