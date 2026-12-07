# Copyright (c) 2026 nurefexc
# SPDX-License-Identifier: MIT
"""Built-in defaults and configuration schema constants.

The aliases below are the compiled-in fallback. The project also tracks a
``config/`` directory with the same aliases, which ``scrawl config --init``
uses when it creates the user's runtime files.
"""

from __future__ import annotations

from typing import Any

DEFAULT_PEN_COLOR = "#ff3b30"
DEFAULT_PEN_SIZE = 4.0
DEFAULT_ERASER_SIZE = 30.0
DEFAULT_TEXT_COLOR = "#ff3b30"
DEFAULT_TEXT_SIZE = 32.0
DEFAULT_SHAPE_SIZE = 4.0
DEFAULT_FONT = "sans"

DEFAULT_CONFIG: dict[str, Any] = {
    "colors": {
        "red": "#ff3b30",
        "orange": "#ff9500",
        "yellow": "#ffcc00",
        "green": "#34c759",
        "neon": "#00ff9d",
        "blue": "#0a84ff",
        "indigo": "#5e5ce6",
        "purple": "#bf5af2",
        "pink": "#ff2d55",
        "white": "#ffffff",
        "black": "#000000",
        "tokyo-text": "#c0caf5",
        "tokyo-blue": "#7aa2f7",
        "tokyo-red": "#f7768e",
        "tokyo-green": "#9ece6a",
        "tokyo-yellow": "#e0af68",
        "tokyo-cyan": "#7dcfff",
        "tokyo-purple": "#bb9af7",
    },
    "sizes": {
        "hairline": 2,
        "thin": 4,
        "normal": 8,
        "bold": 16,
        "marker": 24,
        "eraser": 30,
        "eraser-large": 60,
        "eraser-xl": 100,
        "text-small": 20,
        "text": 32,
        "text-large": 48,
        "text-xl": 72,
    },
    "groups": {
        "pen": ["hairline", "thin", "normal", "bold", "marker"],
        "eraser": ["eraser", "eraser-large", "eraser-xl"],
        "text": ["text-small", "text", "text-large", "text-xl"],
        "shape": ["hairline", "thin", "normal", "bold", "marker"],
    },
    "behavior": {
        "exit_on_any_key": True,
    },
    "shapes": {
            'circle': {
                'path': 'M 1 0 A 1 1 0 0 0 -1 0 A 1 1 0 0 0 1 0 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'square': {
                'path': 'M -1 -1 H 1 V 1 H -1 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'triangle': {
                'path': 'M 0 -1 L 1 1 H -1 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'arrow': {
                'path': 'M -1 -0.35 L 0.3 -0.35 L 0.3 -1 L 1 0 L 0.3 1 L 0.3 0.35 L -1 0.35 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
                'directional': True,
            },
            'line': {
                'path': 'M -1 0 L 1 0',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
                'closed': False,
                'directional': True,
            },
            'diamond': {
                'path': 'M 0 -1 L 1 0 L 0 1 L -1 0 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'star': {
                'path': 'M 0 -1 L 0.2245 -0.309 L 0.9511 -0.309 L 0.3633 0.118 L 0.5878 0.809 L 0 0.382 L -0.5878 0.809 L -0.3633 0.118 L -0.9511 -0.309 L -0.2245 -0.309 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'ellipse': {
                'path': 'M 1 0 A 1 0.65 0 0 0 -1 0 A 1 0.65 0 0 0 1 0 Z',
                'viewBox': [-1.0, -0.65, 2.0, 1.3],
            },
            'rect': {
                'path': 'M -1 -0.65 H 1 V 0.65 H -1 Z',
                'viewBox': [-1.0, -0.65, 2.0, 1.3],
            },
            'rounded-rect': {
                'path': 'M -0.8 -0.65 H 0.8 A 0.2 0.2 0 0 1 1 -0.45 V 0.45 A 0.2 0.2 0 0 1 0.8 0.65 H -0.8 A 0.2 0.2 0 0 1 -1 0.45 V -0.45 A 0.2 0.2 0 0 1 -0.8 -0.65 Z',
                'viewBox': [-1.0, -0.65, 2.0, 1.3],
            },
            'pentagon': {
                'path': 'M 0 -1 L 0.9511 -0.309 L 0.5878 0.809 L -0.5878 0.809 L -0.9511 -0.309 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'hexagon': {
                'path': 'M -0.5 -1 L 0.5 -1 L 1 0 L 0.5 1 L -0.5 1 L -1 0 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'octagon': {
                'path': 'M -0.4142 -1 L 0.4142 -1 L 1 -0.4142 L 1 0.4142 L 0.4142 1 L -0.4142 1 L -1 0.4142 L -1 -0.4142 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'cross': {
                'path': 'M -0.35 -1 H 0.35 V -0.35 H 1 V 0.35 H 0.35 V 1 H -0.35 V 0.35 H -1 V -0.35 H -0.35 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'x': {
                'path': 'M -0.75 -1 L 0 -0.25 L 0.75 -1 L 1 -0.75 L 0.25 0 L 1 0.75 L 0.75 1 L 0 0.25 L -0.75 1 L -1 0.75 L -0.25 0 L -1 -0.75 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'check': {
                'path': 'M -0.9 0.1 L -0.25 0.75 L 0.95 -0.75 L 0.7 -1 L -0.25 0.2 L -0.65 -0.2 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'heart': {
                'path': 'M 0 0.9 L -0.15 0.75 C -0.7 0.25 -1 -0.05 -1 -0.45 C -1 -0.78 -0.74 -1 -0.45 -1 C -0.28 -1 -0.11 -0.92 0 -0.78 C 0.11 -0.92 0.28 -1 0.45 -1 C 0.74 -1 1 -0.78 1 -0.45 C 1 -0.05 0.7 0.25 0.15 0.75 Z',
                'viewBox': [-1.0, -1.0, 2.0, 2.0],
            },
            'cloud': {
                'path': 'M -0.35 0.7 H 0.55 A 0.45 0.45 0 0 0 0.55 -0.2 A 0.35 0.35 0 0 0 0.15 -0.25 A 0.45 0.45 0 0 0 -0.65 -0.2 A 0.35 0.35 0 0 0 -0.75 0.45 A 0.25 0.25 0 0 0 -0.35 0.7 Z',
                'viewBox': [-1.0, -0.7, 2.0, 1.4],
            },
            'bubble': {
                'path': 'M -0.8 -0.8 H 0.8 A 0.2 0.2 0 0 1 1 -0.6 V 0.3 A 0.2 0.2 0 0 1 0.8 0.5 H -0.1 L -0.45 0.85 L -0.35 0.5 H -0.8 A 0.2 0.2 0 0 1 -1 0.3 V -0.6 A 0.2 0.2 0 0 1 -0.8 -0.8 Z',
                'viewBox': [-1.0, -0.8, 2.0, 1.6],
            },
        },
    "defaults": {
        "pen": {"color": "red", "size": "thin"},
        "eraser": {"size": "eraser"},
        "text": {"color": "red", "size": "text", "font": "sans"},
        "shape": {"color": "red", "size": "thin", "filled": False},
    },
}

SET_FIELDS = {
    "color": ("pen", "color"),
    "size": ("pen", "size"),
    "pen-color": ("pen", "color"),
    "pen-size": ("pen", "size"),
    "eraser-size": ("eraser", "size"),
    "text-color": ("text", "color"),
    "text-size": ("text", "size"),
    "text-font": ("text", "font"),
    "text-bold": ("text", "bold"),
    "text-italic": ("text", "italic"),
    "shape-color": ("shape", "color"),
    "shape-size": ("shape", "size"),
    "shape-filled": ("shape", "filled"),
    "exit-on-any-key": ("behavior", "exit_on_any_key"),
}

CONFIG_SECTIONS = ("colors", "sizes", "groups", "behavior", "shapes")
CONFIG_FILENAMES = {
    "colors": "colors.json",
    "sizes": "sizes.json",
    "groups": "groups.json",
    "behavior": "behavior.json",
    "shapes": "shapes.json",
}
LEGACY_CONFIG_FILENAME = "config.json"
