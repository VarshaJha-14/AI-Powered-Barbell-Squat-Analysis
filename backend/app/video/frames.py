"""Sequential frame reader for normalized CFR videos."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

import av
import numpy as np


def iter_video_frames(video_path: Path, fps: float) -> Iterator[tuple[int, float, np.ndarray]]:
    """Yield (frame_index, timestamp_s, rgb_uint8_array) sequentially."""
    container = av.open(str(video_path))
    try:
        for idx, frame in enumerate(container.decode(video=0)):
            rgb = frame.to_ndarray(format="rgb24")
            t = round(idx / fps, 4)
            yield idx, t, rgb
    finally:
        container.close()
