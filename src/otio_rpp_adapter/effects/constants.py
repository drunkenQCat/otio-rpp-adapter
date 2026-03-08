"""
Effect constants for DaVinci Resolve compatibility.
"""

from typing import List, Dict, Any


# Standard video effects for Resolve (must be in this order)
STANDARD_VIDEO_EFFECTS: List[Dict[str, Any]] = [
    {"name": "Transform", "chinese_name": "变换", "type": 2},
    {"name": "Cropping", "chinese_name": "裁切", "type": 3},
    {"name": "Dynamic Zoom", "chinese_name": "动态缩放", "type": 59},
    {"name": "Composite", "chinese_name": "合成", "type": 1},
    {"name": "Lens Correction", "chinese_name": "镜头校正", "type": 43},
    {"name": "Retime and Scaling", "chinese_name": "变速与缩放设置", "type": 22},
    {"name": "Video Faders", "chinese_name": "视频推子", "type": 36},
]

# Fairlight audio effects for Resolve (audio tracks only)
FAIRLIGHT_AUDIO_EFFECTS: List[Dict[str, Any]] = [
    {"name": "Fairlight Clip Volume and Fades", "chinese_name": "音量", "type": 62},
    {"name": "Fairlight Clip Pan", "chinese_name": "声像", "type": 72},
    {"name": "Fairlight Clip Pitch", "chinese_name": "音调", "type": 67},
    {"name": "Fairlight Clip Equaliser", "chinese_name": "均衡器", "type": 64},
]

# EQ band parameters
EQ_BAND_PARAMS: List[Dict[str, Any]] = [
    {"index": 0, "enabled": False},
    {"index": 1, "enabled": True},
    {"index": 2, "enabled": True},
    {"index": 3, "enabled": False},
]

# Effect type constants
TRANSFORM_TYPE = 2
CROPPING_TYPE = 3
DYNAMIC_ZOOM_TYPE = 59
COMPOSITE_TYPE = 1
LENS_CORRECTION_TYPE = 43
RETIME_SCALING_TYPE = 22
VIDEO_FADERS_TYPE = 36
FAIRLIGHT_VOLUME_TYPE = 62
FAIRLIGHT_PAN_TYPE = 72
FAIRLIGHT_PITCH_TYPE = 67
FAIRLIGHT_EQ_TYPE = 64
FAIRLIGHT_EQ_BAND_TYPE = 63

# Fade shape mapping
FADE_SHAPE_MAP = {
    0: "Linear",
    1: "S-Curve",
    2: "Exponential",
    3: "Logarithmic",
    4: "Inverted S-Curve",
    5: "Fast In",
    6: "Fast Out",
}
