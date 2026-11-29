"""UntrustedText type and utilities conforming to SPEC-L0-04."""

from __future__ import annotations

import re
from typing import Any
from pydantic_core import core_schema


class UntrustedText(str):
    """String wrapper designating YouTube-originating text as untrusted data (SPEC-L0-04).

    Prevents raw injection into prompt templates, system instructions, or commands.
    """

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: Any, handler: Any) -> core_schema.CoreSchema:
        return core_schema.no_info_after_validator_function(
            cls,
            core_schema.str_schema(),
        )

    
    def sanitize(self, max_length: int = 300) -> str:
        """Remove ASCII control characters, collapse whitespace, and truncate."""
        # Convert newlines, carriage returns, and tabs into spaces.
        collapsed = re.sub(r"[\r\n\t]+", " ", str(self))

        # Remove remaining ASCII control characters (C0 controls and DEL).
        collapsed = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", collapsed)

        # Normalize whitespace and remove leading/trailing spaces.
        collapsed = re.sub(r"\s{2,}", " ", collapsed).strip()

        if len(collapsed) > max_length:
            return collapsed[:max_length].rstrip() + "..."

        return collapsed


    def __repr__(self) -> str:
        return f"UntrustedText({super().__repr__()})"
