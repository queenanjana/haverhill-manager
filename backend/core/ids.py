"""UUIDv7 identifiers (time-ordered), returned as strings."""

import os
import time
import uuid
from datetime import datetime


def uuid7(at: datetime | None = None) -> str:
    """`at` sets the time part, so rows stamped with the application clock also sort by it (staging shifts it)."""
    millis = int(at.timestamp() * 1000) if at is not None else time.time_ns() // 1_000_000
    rand = int.from_bytes(os.urandom(10), "big")
    value = (millis & 0xFFFF_FFFF_FFFF) << 80
    value |= 0x7 << 76  # version 7
    value |= ((rand >> 62) & 0xFFF) << 64  # rand_a, 12 bits
    value |= 0b10 << 62  # RFC 9562 variant
    value |= rand & 0x3FFF_FFFF_FFFF_FFFF  # rand_b, 62 bits
    return str(uuid.UUID(int=value))
