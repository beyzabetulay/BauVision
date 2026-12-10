"""One stream-selection policy shared by header inspection and decoding."""

from collections.abc import Iterable

from baufortschritt.ingestion.errors import ErrorCode, InventoryError


def select_video_stream_index(streams: Iterable[tuple[int, bool, bool]]) -> int:
    """Values are (index, default, attached picture); cover art is never selected."""
    candidates = [(not default, index) for index, default, attached in streams if not attached]
    if not candidates:
        raise InventoryError(ErrorCode.NO_VIDEO)
    return min(candidates)[1]
