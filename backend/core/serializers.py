"""Shared DRF serializer pieces: unknown fields are rejected (boundary validation)."""

import re
from typing import Any

from rest_framework import serializers


class StrictSerializer(serializers.Serializer[dict[str, Any]]):
    def to_internal_value(self, data: Any) -> dict[str, Any]:
        """Also used for nested serializers, which have no `initial_data` of their own."""
        if isinstance(data, dict):
            unknown = sorted(set(data) - set(self.fields))
            if unknown:
                raise serializers.ValidationError({name: "Unknown field." for name in unknown})
        result: dict[str, Any] = super().to_internal_value(data)
        return result


class UtcDateTimeField(serializers.DateTimeField):
    """Timestamps must carry a zone (`Z` or an offset); naive values are rejected, never guessed."""

    def to_internal_value(self, value: Any) -> Any:
        if isinstance(value, str) and not re.search(r"(Z|[+-]\d{2}:\d{2})$", value.strip()):
            self.fail("invalid", format="2026-12-05T18:49:12.345Z")
        return super().to_internal_value(value)
