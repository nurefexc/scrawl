# Copyright (c) 2026 nurefexc
# SPDX-License-Identifier: MIT
"""Interactive draft, selection and handle editing for shape mode."""

from __future__ import annotations

import math
from typing import Optional

from .model import Drawing, ShapeItem
from .shapes import (
    can_commit,
    decoration_bbox,
    handle_positions,
    hit_handle,
    inside,
    make_shape,
    make_shape_centered,
    to_local,
    union_bounds,
    update_bbox,
)

Bounds = tuple[float, float, float, float]
Point = tuple[float, float]

CORNER_HANDLES = ("nw", "ne", "se", "sw")


class ShapeTool:
    """Own the in-progress shape and the shape selected for editing.

    Pointer methods return the screen region that needs repainting, or None
    when nothing visible changed. Committed shapes are added to the supplied
    drawing on release.
    """

    def __init__(
        self,
        drawing: Drawing,
        kind: str,
        color: tuple[float, float, float, float],
        line_width: float,
        filled: bool = False,
        shapes_config: Optional[dict] = None,
    ) -> None:
        self.drawing = drawing
        self.kind = kind
        self.color = color
        self.line_width = line_width
        self.filled = filled
        self.shapes_config = shapes_config or {}

        self.draft: Optional[ShapeItem] = None
        self.selected: Optional[ShapeItem] = None
        self.handle: Optional[str] = None

        self.start: Point = (0.0, 0.0)
        self.origin: Point = (0.0, 0.0)
        self.original_size: Point = (0.0, 0.0)
        self.original_rotation = 0.0
        self._decoration: Optional[Bounds] = None

    # -- decoration tracking ---------------------------------------------

    def _decoration_now(self) -> Optional[Bounds]:
        boxes: list[Optional[Bounds]] = []
        if self.draft is not None:
            boxes.append(self.draft.bbox)
        if self.selected is not None:
            boxes.append(decoration_bbox(self.selected))
        return union_bounds(*boxes)

    def _refresh(self) -> Optional[Bounds]:
        old = self._decoration
        self._decoration = self._decoration_now()
        return union_bounds(old, self._decoration)

    def _begin_edit(self, handle: str, x: float, y: float) -> None:
        if self.selected is None:
            return
        self.handle = handle
        self.start = (x, y)
        self.origin = (self.selected.cx, self.selected.cy)
        self.original_size = (self.selected.width, self.selected.height)
        self.original_rotation = self.selected.rotation

    def place_initial(self, cx: float, cy: float) -> Optional[Bounds]:
        """Place a default-sized shape and select it for immediate editing."""
        item = make_shape_centered(
            self.kind,
            cx,
            cy,
            self.line_width,
            self.color,
            self.line_width,
            self.filled,
            self.shapes_config,
        )
        self.drawing.add(item)
        self.selected = item
        self._decoration = self._decoration_now()
        return self._decoration

    # -- pointer events ---------------------------------------------------

    def press(self, x: float, y: float) -> Optional[Bounds]:
        old = self._decoration

        if self.selected is not None:
            handle = hit_handle(self.selected, x, y)
            if handle is not None:
                self._begin_edit(handle, x, y)
                return None
            if inside(self.selected, x, y):
                self._begin_edit("move", x, y)
                return None
            self.selected = None
            self.handle = None

        self.draft = make_shape(
            self.kind,
            (x, y),
            (x, y),
            self.color,
            self.line_width,
            self.filled,
            self.shapes_config,
        )
        self.start = (x, y)
        self._decoration = self._decoration_now()
        return union_bounds(old, self._decoration)

    def motion(
        self, x: float, y: float, shift: bool = False
    ) -> Optional[Bounds]:
        if self.draft is not None:
            old = self._decoration
            self.draft = make_shape(
                self.kind,
                self.start,
                (x, y),
                self.color,
                self.line_width,
                self.filled,
                self.shapes_config,
            )
            self._decoration = self._decoration_now()
            return union_bounds(old, self._decoration)

        item = self.selected
        if item is None or self.handle is None:
            return None

        old_item = item.bbox
        old_decoration = self._decoration

        if self.handle == "move":
            item.cx = self.origin[0] + (x - self.start[0])
            item.cy = self.origin[1] + (y - self.start[1])
        elif self.handle == "rotate":
            if not self._rotate(item, x, y, shift):
                return None
        else:
            self._resize(item, x, y, shift)

        update_bbox(item)
        self._decoration = self._decoration_now()
        return union_bounds(
            old_item,
            item.bbox,
            old_decoration,
            self._decoration,
        )

    def release(
        self, x: float, y: float, shift: bool = False
    ) -> Optional[Bounds]:
        if self.handle is not None:
            self.handle = None
            return None

        draft = self.draft
        if draft is None:
            return None

        dirty = self.motion(x, y, shift)
        self.draft = None
        old = self._decoration

        if can_commit(draft):
            update_bbox(draft)
            self.drawing.add(draft)
            self.selected = draft
            self._decoration = self._decoration_now()
            return union_bounds(dirty, old, draft.bbox, self._decoration)

        self._decoration = self._decoration_now()
        return union_bounds(dirty, old, self._decoration)

    def cancel(self) -> Optional[Bounds]:
        """Discard the draft and selection; return the region to repaint."""
        old = self._decoration
        self.draft = None
        self.selected = None
        self.handle = None
        self._decoration = None
        return old

    # -- editing helpers --------------------------------------------------

    def _rotate(
        self, item: ShapeItem, x: float, y: float, shift: bool
    ) -> bool:
        start_x = self.start[0] - item.cx
        start_y = self.start[1] - item.cy
        current_x = x - item.cx
        current_y = y - item.cy
        if math.hypot(start_x, start_y) < 2.0:
            return False
        if math.hypot(current_x, current_y) < 2.0:
            return False
        angle = (
            self.original_rotation
            + math.atan2(current_y, current_x)
            - math.atan2(start_y, start_x)
        )
        if shift:
            step = math.pi / 12.0
            angle = round(angle / step) * step
        item.rotation = angle
        return True

    def _resize(
        self, item: ShapeItem, x: float, y: float, shift: bool
    ) -> None:
        local_x, local_y = to_local(item, x, y)
        half_w = max(MIN_SHAPE_SIZE / 2.0, abs(local_x))
        half_h = max(MIN_SHAPE_SIZE / 2.0, abs(local_y))

        original_w, original_h = self.original_size
        if shift and original_h > 0.0:
            ratio = original_w / original_h
            if ratio > 0.0:
                half_h = max(MIN_SHAPE_SIZE / 2.0, half_w / ratio)

        item.width = half_w * 2.0
        item.height = half_h * 2.0

    # -- overlay drawing --------------------------------------------------

    def draw_overlay(self, renderer, cr) -> None:
        if self.draft is not None:
            renderer.render_shape(cr, self.draft)
        if self.selected is not None:
            renderer.draw_shape_selection(
                cr,
                self.selected,
                handle_positions(self.selected),
                self.handle,
            )
