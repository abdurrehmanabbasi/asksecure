"""Untrusted content framing helpers so repository files and tool outputs cannot act as instructions."""

from __future__ import annotations

import html


def frame_untrusted_data(source: str, content: str) -> str:
    """Wrap untrusted file/tool content in explicit data-only boundaries."""
    escaped = html.escape(content, quote=False)
    return (
        f'<untrusted_data source="{source}" authority="none">\n'
        f"{escaped}\n"
        f"</untrusted_data>"
    )
