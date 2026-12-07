# Copyright (c) 2026 nurefexc
# SPDX-License-Identifier: MIT
"""Geometry and SVG-path rendering for vector shape items.

Shape definitions come from config (``shapes.json``). Each definition is a
small JSON object with an SVG path ``d`` string and a ``viewBox``. Built-in
defaults are shipped in ``config/shapes.json`` and mirrored in
``scrawl.defaults`` as a fallback.
"""

from __future__ import annotations

import math
import os
import re
from typing import Any, Optional

from .model import ShapeItem
from .paths import bundled_config_dir

Point = tuple[float, float]
Bounds = tuple[float, float, float, float]
PathCommand = tuple[Any, ...]

MIN_SHAPE_SIZE = 4.0
MIN_COMMIT_SIZE = 8.0
HANDLE_SIZE = 10.0
HANDLE_HIT_RADIUS = 14.0
ROTATE_DISTANCE = 30.0

_HANDLE_ORDER = ("rotate", "nw", "ne", "se", "sw")
DEFAULT_VIEW_BOX: Bounds = (-1.0, -1.0, 2.0, 2.0)

# Built-in names are kept as a convenience fallback when no config is loaded.
BUILTIN_SHAPE_NAMES = (
    "circle",
    "square",
    "triangle",
    "arrow",
    "line",
    "diamond",
    "star",
)


def shape_names(shapes_config: Optional[dict[str, Any]] = None) -> list[str]:
    """Return available shape names, preferring config order."""
    if shapes_config:
        return [str(name) for name in shapes_config.keys()]
    return list(BUILTIN_SHAPE_NAMES)


def _coerce_view_box(value: Any) -> Bounds:
    if (
        isinstance(value, (list, tuple))
        and len(value) == 4
        and all(isinstance(n, (int, float)) and not isinstance(n, bool) for n in value)
    ):
        x, y, w, h = (float(n) for n in value)
        if w != 0 and h != 0:
            return (x, y, w, h)
    return DEFAULT_VIEW_BOX


def _definition_from_value(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        return {"path": value, "viewBox": DEFAULT_VIEW_BOX, "closed": True}
    if not isinstance(value, dict):
        raise ValueError("shape definition must be an object")
    definition: dict[str, Any] = {
        "path": str(value.get("path", "")),
        "viewBox": _coerce_view_box(value.get("viewBox", DEFAULT_VIEW_BOX)),
        "closed": bool(value.get("closed", True)),
        "directional": bool(value.get("directional", False)),
    }
    file_path = value.get("file")
    if isinstance(file_path, str) and file_path.strip():
        definition["file"] = file_path
    if not definition["path"] and "file" not in definition:
        raise ValueError("shape definition needs 'path' or 'file'")
    return definition


def resolve_shape(
    name: object, shapes_config: Optional[dict[str, Any]] = None
) -> tuple[str, dict[str, Any]]:
    """Resolve a shape name/alias to a canonical name and definition."""
    shapes_config = shapes_config or {}
    wanted = str(name).strip()
    if not wanted:
        raise ValueError("shape name must not be empty")

    aliases = {str(key).lower(): str(key) for key in shapes_config.keys()}
    key = aliases.get(wanted.lower(), wanted)
    value = shapes_config.get(key)

    # Allow alias strings.
    seen: set[str] = set()
    while isinstance(value, str):
        if key.lower() in seen:
            raise ValueError(f"shape alias loop: {name!r}")
        seen.add(key.lower())
        key2 = str(value).strip()
        key = aliases.get(key2.lower(), key2)
        value = shapes_config.get(key)

    if value is None:
        available = ", ".join(shape_names(shapes_config)) or ", ".join(BUILTIN_SHAPE_NAMES)
        raise ValueError(f"unknown shape: {name!r} (choose from {available})")

    definition = _definition_from_value(value)
    if not definition.get("path") and definition.get("file"):
        loaded = _load_svg_file(definition["file"])
        # Keep explicit JSON flags over file defaults.
        merged = {**loaded, **{k: v for k, v in definition.items() if k in ("closed", "directional", "viewBox") or k not in loaded}}
        # But ensure path/viewBox come from file when not explicitly set in JSON
        if definition.get("path"):
            merged["path"] = definition["path"]
        if "viewBox" in definition:
            merged["viewBox"] = definition["viewBox"]
        if "closed" in definition:
            merged["closed"] = definition["closed"]
        if "directional" in definition:
            merged["directional"] = definition["directional"]
        definition = merged
    if not definition.get("path"):
        raise ValueError(f"shape {name!r} has no SVG path")
    definition.setdefault("closed", True)
    definition.setdefault("directional", False)
    definition.setdefault("viewBox", DEFAULT_VIEW_BOX)
    return key, definition


def normalize_kind(
    value: object, shapes_config: Optional[dict[str, Any]] = None
) -> str:
    """Return the canonical shape name."""
    name, _definition = resolve_shape(value, shapes_config)
    return name


def _resolve_svg_file(path: str) -> str:
    if os.path.isabs(path) and os.path.exists(path):
        return path
    candidates = [path]
    if not os.path.isabs(path):
        xdg = os.environ.get("XDG_CONFIG_HOME")
        if not xdg:
            xdg = os.path.join(os.path.expanduser("~"), ".config")
        config_shapes = os.path.join(xdg, "scrawl", "shapes")
        bundled_shapes = os.path.join(bundled_config_dir(), "shapes")
        for base in (os.path.join(xdg, "scrawl"), config_shapes, bundled_config_dir(), bundled_shapes):
            candidates.append(os.path.join(base, path))
        # also basename
        name = os.path.basename(path)
        for base in (config_shapes, bundled_shapes):
            candidates.append(os.path.join(base, name))
    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate
    return path


def _load_svg_file(path: str) -> dict[str, Any]:
    """Best-effort extraction of a path and viewBox from an SVG file."""
    resolved = _resolve_svg_file(path)
    try:
        with open(resolved, "r", encoding="utf-8") as handle:
            text = handle.read()
    except OSError as exc:
        raise ValueError(f"could not read SVG file {path!r}: {exc}") from exc

    view_box = DEFAULT_VIEW_BOX
    box_match = re.search(r"viewBox\s*=\s*['\"]([^'\"]+)['\"]", text, re.I)
    if box_match:
        parts = [float(n) for n in re.findall(r"[-+]?[0-9]*\.?[0-9]+", box_match.group(1))]
        if len(parts) == 4:
            view_box = (parts[0], parts[1], parts[2], parts[3])

    path_match = re.search(r"\bd\s*=\s*['\"]([^'\"]+)['\"]", text)
    if not path_match:
        # Very small fallback for basic SVG shapes.
        circle = re.search(r"<circle\b([^>]*)>", text, re.I)
        if circle:
            attrs = circle.group(1)
            cx = _attr_float(attrs, "cx", 0.0)
            cy = _attr_float(attrs, "cy", 0.0)
            r = _attr_float(attrs, "r", 1.0)
            return {
                "path": f"M {cx + r} {cy} A {r} {r} 0 0 0 {cx - r} {cy} A {r} {r} 0 0 0 {cx + r} {cy} Z",
                "viewBox": (cx - r, cy - r, 2 * r, 2 * r),
                "closed": True,
            }
        rect = re.search(r"<rect\b([^>]*)>", text, re.I)
        if rect:
            attrs = rect.group(1)
            x = _attr_float(attrs, "x", 0.0)
            y = _attr_float(attrs, "y", 0.0)
            w = _attr_float(attrs, "width", 1.0)
            h = _attr_float(attrs, "height", 1.0)
            return {
                "path": f"M {x} {y} H {x + w} V {y + h} H {x} Z",
                "viewBox": (x, y, w, h),
                "closed": True,
            }
        raise ValueError(f"no SVG path data found in {path!r}")

    return {"path": path_match.group(1), "viewBox": view_box, "closed": True}


def _attr_float(attrs: str, name: str, default: float) -> float:
    match = re.search(rf"\b{name}\s*=\s*['\"]([^'\"]+)['\"]", attrs, re.I)
    if not match:
        return default
    try:
        return float(match.group(1))
    except ValueError:
        return default


# -- SVG path parsing -----------------------------------------------------

_TOKEN_RE = re.compile(r"[A-Za-z]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?")


def _parse_path(path: str) -> list[PathCommand]:
    tokens = _TOKEN_RE.findall(path or "")
    commands: list[PathCommand] = []
    index = 0
    current = "M"

    def take(count: int) -> list[float]:
        nonlocal index
        if index + count > len(tokens):
            raise ValueError("truncated SVG path")
        values = [float(token) for token in tokens[index:index + count]]
        index += count
        return values

    while index < len(tokens):
        token = tokens[index]
        if re.match(r"^[A-Za-z]$", token):
            current = token
            index += 1
        elif current == "m":
            # Implicit command after moveto is lineto.
            pass
        elif current == "M":
            # Implicit command after moveto is lineto.
            pass
        else:
            # Keep current command for implicit repetition.
            pass

        cmd = current
        if cmd in "Mm":
            x, y = take(2)
            commands.append((cmd, x, y))
            current = "l" if cmd == "m" else "L"
        elif cmd in "LlTt":
            x, y = take(2)
            commands.append((cmd, x, y))
        elif cmd in "Hh":
            (x,) = take(1)
            commands.append((cmd, x))
        elif cmd in "Vv":
            (y,) = take(1)
            commands.append((cmd, y))
        elif cmd in "Cc":
            values = take(6)
            commands.append((cmd, *values))
        elif cmd in "SsQq":
            values = take(4)
            commands.append((cmd, *values))
        elif cmd in "Aa":
            values = take(7)
            commands.append((cmd, *values))
        elif cmd in "Zz":
            commands.append(("Z",))
        else:
            raise ValueError(f"unsupported SVG path command: {cmd!r}")
    return commands


_PATH_CACHE: dict[str, list[PathCommand]] = {}


def parsed_path(path: str) -> list[PathCommand]:
    cached = _PATH_CACHE.get(path)
    if cached is None:
        cached = _parse_path(path)
        _PATH_CACHE[path] = cached
    return cached


def union_bounds(*boxes: Optional[Bounds]) -> Optional[Bounds]:
    """Return the union of the non-empty boxes."""
    present = [box for box in boxes if box is not None]
    if not present:
        return None
    return (
        min(box[0] for box in present),
        min(box[1] for box in present),
        max(box[2] for box in present),
        max(box[3] for box in present),
    )


def _scaled_view_box(item: ShapeItem) -> Bounds:
    vx, vy, vw, vh = item.view_box
    if vw == 0 or vh == 0:
        vx, vy, vw, vh = DEFAULT_VIEW_BOX
    sx = item.width / abs(vw)
    sy = item.height / abs(vh)
    return (vx, vy, vw, vh, sx, sy)  # type: ignore[return-value]


def _map_point(item: ShapeItem, x: float, y: float) -> Point:
    vx, vy, vw, vh = item.view_box
    if vw == 0 or vh == 0:
        vx, vy, vw, vh = DEFAULT_VIEW_BOX
    # Map SVG viewBox coordinates to local centered box coordinates.
    nx = (x - vx) / vw - 0.5
    ny = (y - vy) / vh - 0.5
    return (nx * item.width, ny * item.height)


def make_shape(
    kind: str,
    start: Point,
    end: Point,
    color: tuple[float, float, float, float],
    line_width: float,
    filled: bool = False,
    shapes_config: Optional[dict[str, Any]] = None,
) -> ShapeItem:
    """Build a shape from a pointer drag."""
    name, definition = resolve_shape(kind, shapes_config)
    x0, y0 = start
    x1, y1 = end
    directional = bool(definition.get("directional", False))

    if directional:
        dx, dy = x1 - x0, y1 - y0
        length = max(1.0, math.hypot(dx, dy))
        thickness = max(1.0, line_width * 3.0, length * 0.3)
        item = ShapeItem(
            kind=name,
            cx=(x0 + x1) / 2.0,
            cy=(y0 + y1) / 2.0,
            width=length,
            height=thickness,
            color=color,
            line_width=line_width,
            rotation=math.atan2(dy, dx),
            filled=filled,
            path=str(definition.get("path", "")),
            view_box=_coerce_view_box(definition.get("viewBox", DEFAULT_VIEW_BOX)),
            closed=bool(definition.get("closed", True)),
            directional=True,
        )
    else:
        item = ShapeItem(
            kind=name,
            cx=(x0 + x1) / 2.0,
            cy=(y0 + y1) / 2.0,
            width=max(1.0, abs(x1 - x0)),
            height=max(1.0, abs(y1 - y0)),
            color=color,
            line_width=line_width,
            filled=filled,
            path=str(definition.get("path", "")),
            view_box=_coerce_view_box(definition.get("viewBox", DEFAULT_VIEW_BOX)),
            closed=bool(definition.get("closed", True)),
            directional=False,
        )

    update_bbox(item)
    return item


def make_shape_centered(
    kind: str,
    cx: float,
    cy: float,
    size: float,
    color: tuple[float, float, float, float],
    line_width: float,
    filled: bool = False,
    shapes_config: Optional[dict[str, Any]] = None,
) -> ShapeItem:
    """Create a default-sized shape centered at a point."""
    name, definition = resolve_shape(kind, shapes_config)
    view_box = _coerce_view_box(definition.get("viewBox", DEFAULT_VIEW_BOX))
    _vx, _vy, vw, vh = view_box
    aspect = abs(vw / vh) if vh else 1.0
    directional = bool(definition.get("directional", False))

    if directional:
        width = max(80.0, size * 18.0)
        height = max(24.0, width * 0.28)
    else:
        width = max(60.0, size * 14.0)
        height = width / aspect if aspect else width

    item = ShapeItem(
        kind=name,
        cx=cx,
        cy=cy,
        width=width,
        height=height,
        color=color,
        line_width=line_width,
        rotation=0.0,
        filled=filled,
        path=str(definition.get("path", "")),
        view_box=view_box,
        closed=bool(definition.get("closed", True)),
        directional=directional,
    )
    update_bbox(item)
    return item


def can_commit(item: ShapeItem) -> bool:
    """Return whether a draft is large enough to keep."""
    if item.directional:
        return item.width >= MIN_COMMIT_SIZE
    return item.width >= MIN_SHAPE_SIZE and item.height >= MIN_SHAPE_SIZE


def corner_points(item: ShapeItem) -> list[Point]:
    """Return the four rotated corners in screen coordinates."""
    half_w = item.width / 2.0
    half_h = item.height / 2.0
    return [
        from_local(item, -half_w, -half_h),
        from_local(item, half_w, -half_h),
        from_local(item, half_w, half_h),
        from_local(item, -half_w, half_h),
    ]


def update_bbox(item: ShapeItem) -> None:
    """Recompute the axis-aligned screen bounding box after a change."""
    points = corner_points(item)
    pad = max(1.0, item.line_width / 2.0) + 2.0
    item.bbox = (
        min(point[0] for point in points) - pad,
        min(point[1] for point in points) - pad,
        max(point[0] for point in points) + pad,
        max(point[1] for point in points) + pad,
    )


def from_local(item: ShapeItem, x: float, y: float) -> Point:
    """Map a point from the shape's local coordinates to the screen."""
    cos = math.cos(item.rotation)
    sin = math.sin(item.rotation)
    return (
        item.cx + x * cos - y * sin,
        item.cy + x * sin + y * cos,
    )


def to_local(item: ShapeItem, x: float, y: float) -> Point:
    """Map a screen point into the shape's local coordinates."""
    dx, dy = x - item.cx, y - item.cy
    cos = math.cos(-item.rotation)
    sin = math.sin(-item.rotation)
    return (dx * cos - dy * sin, dx * sin + dy * cos)


def handle_positions(item: ShapeItem) -> dict[str, Point]:
    """Return the resize and rotation handle positions in screen space."""
    half_w = item.width / 2.0
    half_h = item.height / 2.0
    return {
        "nw": from_local(item, -half_w, -half_h),
        "ne": from_local(item, half_w, -half_h),
        "se": from_local(item, half_w, half_h),
        "sw": from_local(item, -half_w, half_h),
        "rotate": from_local(item, 0.0, -half_h - ROTATE_DISTANCE),
    }


def hit_handle(item: ShapeItem, x: float, y: float) -> Optional[str]:
    """Return the handle under a screen point, if any."""
    for name in _HANDLE_ORDER:
        handle_x, handle_y = handle_positions(item)[name]
        if math.hypot(x - handle_x, y - handle_y) <= HANDLE_HIT_RADIUS:
            return name
    return None


def inside(item: ShapeItem, x: float, y: float, padding: float = 2.0) -> bool:
    """Return whether a screen point lies inside the shape's local box."""
    local_x, local_y = to_local(item, x, y)
    return (
        abs(local_x) <= item.width / 2.0 + padding
        and abs(local_y) <= item.height / 2.0 + padding
    )


def decoration_bbox(item: ShapeItem) -> Bounds:
    """Return the region covered by the shape and its selection handles."""
    if item.bbox is None:
        update_bbox(item)
    assert item.bbox is not None
    x0, y0, x1, y1 = item.bbox
    radius = HANDLE_SIZE / 2.0 + 3.0
    for handle_x, handle_y in handle_positions(item).values():
        x0 = min(x0, handle_x - radius)
        y0 = min(y0, handle_y - radius)
        x1 = max(x1, handle_x + radius)
        y1 = max(y1, handle_y + radius)
    return (x0, y0, x1, y1)


def _arc_to_beziers(
    x1: float,
    y1: float,
    rx: float,
    ry: float,
    phi: float,
    large_arc: int,
    sweep: int,
    x2: float,
    y2: float,
) -> list[tuple[float, float, float, float, float, float]]:
    """Convert an SVG arc to one or more cubic Bezier segments."""
    if x1 == x2 and y1 == y2:
        return []
    rx = abs(rx)
    ry = abs(ry)
    if rx == 0 or ry == 0:
        return [(x1, y1, x2, y2, x2, y2)]

    cos_phi = math.cos(phi)
    sin_phi = math.sin(phi)
    dx = (x1 - x2) / 2.0
    dy = (y1 - y2) / 2.0
    x1p = cos_phi * dx + sin_phi * dy
    y1p = -sin_phi * dx + cos_phi * dy

    lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
    if lam > 1:
        scale = math.sqrt(lam)
        rx *= scale
        ry *= scale

    num = max(0.0, rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p)
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    factor = 0.0 if den == 0 else math.sqrt(num / den)
    if large_arc == sweep:
        factor = -factor
    cxp = factor * (rx * y1p / ry)
    cyp = factor * (-ry * x1p / rx)

    cx = cos_phi * cxp - sin_phi * cyp + (x1 + x2) / 2.0
    cy = sin_phi * cxp + cos_phi * cyp + (y1 + y2) / 2.0

    def angle(ux: float, uy: float, vx: float, vy: float) -> float:
        dot = ux * vx + uy * vy
        det = ux * vy - uy * vx
        return math.atan2(det, dot)

    ux = (x1p - cxp) / rx
    uy = (y1p - cyp) / ry
    vx = (-x1p - cxp) / rx
    vy = (-y1p - cyp) / ry
    theta1 = angle(1.0, 0.0, ux, uy)
    delta = angle(ux, uy, vx, vy)
    if not sweep and delta > 0:
        delta -= 2 * math.pi
    elif sweep and delta < 0:
        delta += 2 * math.pi

    segments = max(1, int(math.ceil(abs(delta) / (math.pi / 2.0))))
    step = delta / segments
    result = []
    for i in range(segments):
        t1 = theta1 + i * step
        t2 = t1 + step
        k = 4.0 / 3.0 * math.tan((t2 - t1) / 4.0)
        c1x = math.cos(t1) - k * math.sin(t1)
        c1y = math.sin(t1) + k * math.cos(t1)
        c2x = math.cos(t2) + k * math.sin(t2)
        c2y = math.sin(t2) - k * math.cos(t2)

        def map_pt(px: float, py: float) -> Point:
            return (
                cos_phi * rx * px - sin_phi * ry * py + cx,
                sin_phi * rx * px + cos_phi * ry * py + cy,
            )

        p1 = map_pt(c1x, c1y)
        p2 = map_pt(c2x, c2y)
        p3 = map_pt(math.cos(t2), math.sin(t2))
        result.append((p1[0], p1[1], p2[0], p2[1], p3[0], p3[1]))
    return result


def build_path(cr, item: ShapeItem) -> bool:
    """Append the shape outline to ``cr`` in local coordinates.

    The caller translates and rotates the context beforehand. Returns True when
    the outline is closed and may be filled.
    """
    if not item.path:
        hw, hh = item.width / 2.0, item.height / 2.0
        cr.rectangle(-hw, -hh, item.width, item.height)
        return True

    try:
        commands = parsed_path(item.path)
    except Exception:
        hw, hh = item.width / 2.0, item.height / 2.0
        cr.rectangle(-hw, -hh, item.width, item.height)
        return True

    # Track current point in both viewBox and local coordinates.
    vx_cur = vy_cur = 0.0
    lx = ly = 0.0
    start_lx = start_ly = 0.0
    start_vx = start_vy = 0.0
    last_ctrl: Optional[Point] = None
    last_cmd = ""
    saw_close = False

    def to_local_xy(x: float, y: float) -> Point:
        return _map_point(item, x, y)

    for command in commands:
        cmd = command[0]
        rel = cmd.islower()

        if cmd in "Mm":
            x, y = command[1], command[2]
            if rel:
                x, y = vx_cur + x, vy_cur + y
            lx, ly = to_local_xy(x, y)
            cr.move_to(lx, ly)
            vx_cur, vy_cur = x, y
            start_lx, start_ly = lx, ly
            start_vx, start_vy = x, y
            last_ctrl = None
        elif cmd in "Ll":
            x, y = command[1], command[2]
            if rel:
                x, y = vx_cur + x, vy_cur + y
            lx, ly = to_local_xy(x, y)
            cr.line_to(lx, ly)
            vx_cur, vy_cur = x, y
            last_ctrl = None
        elif cmd in "Hh":
            x = command[1]
            if rel:
                x = vx_cur + x
            y = vy_cur
            lx, ly = to_local_xy(x, y)
            cr.line_to(lx, ly)
            vx_cur = x
            last_ctrl = None
        elif cmd in "Vv":
            y = command[1]
            if rel:
                y = vy_cur + y
            x = vx_cur
            lx, ly = to_local_xy(x, y)
            cr.line_to(lx, ly)
            vy_cur = y
            last_ctrl = None
        elif cmd in "Cc":
            vals = list(command[1:])
            if rel:
                vals = [vals[0] + vx_cur, vals[1] + vy_cur, vals[2] + vx_cur, vals[3] + vy_cur, vals[4] + vx_cur, vals[5] + vy_cur]
            x1, y1 = to_local_xy(vals[0], vals[1])
            x2, y2 = to_local_xy(vals[2], vals[3])
            x3, y3 = to_local_xy(vals[4], vals[5])
            cr.curve_to(x1, y1, x2, y2, x3, y3)
            vx_cur, vy_cur = vals[4], vals[5]
            lx, ly = x3, y3
            last_ctrl = (x2, y2)
        elif cmd in "Ss":
            vals = list(command[1:])
            if rel:
                vals = [vals[0] + vx_cur, vals[1] + vy_cur, vals[2] + vx_cur, vals[3] + vy_cur]
            if last_cmd in "CcSs" and last_ctrl is not None:
                x1 = 2 * lx - last_ctrl[0]
                y1 = 2 * ly - last_ctrl[1]
            else:
                x1, y1 = lx, ly
            x2, y2 = to_local_xy(vals[0], vals[1])
            x3, y3 = to_local_xy(vals[2], vals[3])
            cr.curve_to(x1, y1, x2, y2, x3, y3)
            vx_cur, vy_cur = vals[2], vals[3]
            lx, ly = x3, y3
            last_ctrl = (x2, y2)
        elif cmd in "Qq":
            vals = list(command[1:])
            if rel:
                vals = [vals[0] + vx_cur, vals[1] + vy_cur, vals[2] + vx_cur, vals[3] + vy_cur]
            qx, qy = to_local_xy(vals[0], vals[1])
            x3, y3 = to_local_xy(vals[2], vals[3])
            c1x = lx + 2.0 / 3.0 * (qx - lx)
            c1y = ly + 2.0 / 3.0 * (qy - ly)
            c2x = x3 + 2.0 / 3.0 * (qx - x3)
            c2y = y3 + 2.0 / 3.0 * (qy - y3)
            cr.curve_to(c1x, c1y, c2x, c2y, x3, y3)
            vx_cur, vy_cur = vals[2], vals[3]
            lx, ly = x3, y3
            last_ctrl = (qx, qy)
        elif cmd in "Tt":
            vals = list(command[1:])
            if rel:
                vals = [vals[0] + vx_cur, vals[1] + vy_cur]
            if last_cmd in "QqTt" and last_ctrl is not None:
                qx = 2 * lx - last_ctrl[0]
                qy = 2 * ly - last_ctrl[1]
            else:
                qx, qy = lx, ly
            x3, y3 = to_local_xy(vals[0], vals[1])
            c1x = lx + 2.0 / 3.0 * (qx - lx)
            c1y = ly + 2.0 / 3.0 * (qy - ly)
            c2x = x3 + 2.0 / 3.0 * (qx - x3)
            c2y = y3 + 2.0 / 3.0 * (qy - y3)
            cr.curve_to(c1x, c1y, c2x, c2y, x3, y3)
            vx_cur, vy_cur = vals[0], vals[1]
            lx, ly = x3, y3
            last_ctrl = (qx, qy)
        elif cmd in "Aa":
            rx, ry, phi, large_arc, sweep, x2, y2 = command[1:]
            if rel:
                x2, y2 = vx_cur + x2, vy_cur + y2
            vw, vh = item.view_box[2], item.view_box[3]
            sx = item.width / abs(vw) if vw else 1.0
            sy = item.height / abs(vh) if vh else 1.0
            ex, ey = to_local_xy(x2, y2)
            for seg in _arc_to_beziers(
                lx, ly, abs(rx) * sx, abs(ry) * sy, math.radians(phi),
                int(large_arc), int(sweep), ex, ey,
            ):
                cr.curve_to(*seg)
                lx, ly = seg[4], seg[5]
            vx_cur, vy_cur = x2, y2
            last_ctrl = None
        elif cmd in "Zz":
            cr.close_path()
            lx, ly = start_lx, start_ly
            vx_cur, vy_cur = start_vx, start_vy
            saw_close = True
            last_ctrl = None
        else:
            last_ctrl = None
        last_cmd = cmd

    return bool(item.closed and (saw_close or item.closed))
