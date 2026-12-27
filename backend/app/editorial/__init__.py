from __future__ import annotations

from typing import Any

from app.editorial.batch_01 import BATCH_01
from app.editorial.batch_02 import BATCH_02
from app.editorial.batch_03 import BATCH_03
from app.editorial.batch_04 import BATCH_04
from app.editorial.batch_05 import BATCH_05
from app.editorial.batch_06 import BATCH_06
from app.editorial.batch_07 import BATCH_07
from app.editorial.batch_08 import BATCH_08
from app.editorial.batch_09 import BATCH_09
from app.editorial.batch_10 import BATCH_10
from app.editorial.batch_11 import BATCH_11
from app.editorial.batch_12 import BATCH_12
from app.editorial.batch_13 import BATCH_13

ALL_EDITORIAL_SEGMENTS: dict[str, dict[str, Any]] = {}
for _batch in (
    BATCH_01,
    BATCH_02,
    BATCH_03,
    BATCH_04,
    BATCH_05,
    BATCH_06,
    BATCH_07,
    BATCH_08,
    BATCH_09,
    BATCH_10,
    BATCH_11,
    BATCH_12,
    BATCH_13,
):
    ALL_EDITORIAL_SEGMENTS.update(_batch)
