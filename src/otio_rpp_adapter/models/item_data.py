"""
Item data model for parsed RPP ITEM elements.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class FadeData:
    """Parsed fade parameters (FADEIN or FADEOUT).

    RPP FADEIN/FADEOUT format (7 values):
    [0] preset - 预设类型（0=直线，1=双曲线，4=正抛物线等）
    [1] original_fade_length - 原始 fade 长度（非 crossfade 时使用）
    [2] crossfade_length - crossfade 长度（crossfade 状态时才不为 0）
    [3] original_fade_preset - 原始 fade 的 preset
    [4] paired_item_preset - 配对 item 的 preset（crossfade 时使用）
    [5] crossfade_curve - crossfade curve
    [6] original_fade_curve - 原始 fade curve
    """

    enabled: bool = False
    preset: float = 0.0                    # [0] 预设类型
    original_fade_length: float = 0.0      # [1] 原始 fade 长度
    crossfade_length: float = 0.0          # [2] crossfade 长度
    original_fade_preset: float = 0.0      # [3] 原始 fade preset
    paired_item_preset: float = 0.0        # [4] 配对 item preset
    crossfade_curve: float = 0.0           # [5] crossfade curve
    original_fade_curve: float = 0.0       # [6] 原始 fade curve
    is_crossfade: bool = False             # crossfade_length > 0
    fade_length: float = 0.0               # 实际使用的 fade 长度


@dataclass
class ItemData:
    """Parsed data from an RPP ITEM element."""

    position: float = 0.0
    length: float = 0.0
    name: str = ""
    source_offset: float = 0.0
    target_url: str = ""
    available_duration: float = 0.0
    source_type: str = ""
    fade_in: Optional[FadeData] = None
    fade_out: Optional[FadeData] = None
