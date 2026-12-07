# Copyright (c) 2026 nurefexc
# SPDX-License-Identifier: MIT
"""Configuration files, persisted settings and tool value resolution."""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from typing import Any, Optional

from .colour import Colour
from .defaults import (
    CONFIG_FILENAMES,
    CONFIG_SECTIONS,
    DEFAULT_CONFIG,
    DEFAULT_FONT,
)
from .paths import RuntimePaths, bundled_config_dir


def json_copy(value: Any) -> Any:
    return json.loads(json.dumps(value))


def write_json(path: str, value: Any) -> None:
    RuntimePaths.ensure_private_dir(os.path.dirname(path))
    temporary = f"{path}.tmp.{os.getpid()}"
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.chmod(temporary, 0o600)
    os.replace(temporary, path)


def read_json_object(path: str, description: str) -> dict[str, Any]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise RuntimeError(f"could not read {description} {path}: {exc}")
    except ValueError as exc:
        raise RuntimeError(f"invalid JSON in {path}: {exc}")
    if not isinstance(data, dict):
        raise RuntimeError(
            f"invalid {description} {path}: the root must be an object"
        )
    return data


def merge_config_section(
    config: dict[str, Any], section: str, data: dict[str, Any], path: str
) -> None:
    if section == "colors":
        for alias, value in data.items():
            if not isinstance(value, str) or not value.strip():
                raise RuntimeError(
                    f"invalid colour in {path}: {alias!r} must map to a string"
                )
            config[section][str(alias)] = value
        return

    if section == "sizes":
        for alias, value in data.items():
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or float(value) <= 0
            ):
                raise RuntimeError(
                    f"invalid size in {path}: {alias!r} must map to a positive number"
                )
            config[section][str(alias)] = value
        return

    if section == "groups":
        for group, aliases in data.items():
            if not isinstance(aliases, list) or not all(
                isinstance(alias, str) for alias in aliases
            ):
                raise RuntimeError(
                    f"invalid group in {path}: {group!r} must be a list of aliases"
                )
            config[section][str(group)] = list(aliases)
        return

    if section == "behavior":
        for key, value in data.items():
            if key != "exit_on_any_key":
                raise RuntimeError(
                    f"invalid behavior in {path}: unknown key {key!r}"
                )
            if not isinstance(value, bool):
                raise RuntimeError(
                    f"invalid behavior in {path}: {key!r} must be true or false"
                )
            config[section][key] = value
        return

    if section == "shapes":
        for name, value in data.items():
            key = str(name).strip()
            if not key:
                raise RuntimeError(f"invalid shape in {path}: empty name")
            if isinstance(value, str):
                # Alias to another shape name or builtin.
                config[section][key] = value
                continue
            if not isinstance(value, dict):
                raise RuntimeError(
                    f"invalid shape in {path}: {name!r} must be an object or string"
                )
            shape: dict[str, Any] = {}
            if "file" in value:
                if not isinstance(value["file"], str) or not value["file"].strip():
                    raise RuntimeError(
                        f"invalid shape in {path}: {name!r} file must be a path string"
                    )
                shape["file"] = value["file"]
            if "path" in value:
                if not isinstance(value["path"], str) or not value["path"].strip():
                    raise RuntimeError(
                        f"invalid shape in {path}: {name!r} path must be an SVG path string"
                    )
                shape["path"] = value["path"]
            if "viewBox" in value:
                box = value["viewBox"]
                if (
                    not isinstance(box, list)
                    or len(box) != 4
                    or not all(isinstance(n, (int, float)) and not isinstance(n, bool) for n in box)
                ):
                    raise RuntimeError(
                        f"invalid shape in {path}: {name!r} viewBox must be [x,y,w,h]"
                    )
                shape["viewBox"] = [float(n) for n in box]
            if "closed" in value:
                if not isinstance(value["closed"], bool):
                    raise RuntimeError(
                        f"invalid shape in {path}: {name!r} closed must be true or false"
                    )
                shape["closed"] = value["closed"]
            if "directional" in value:
                if not isinstance(value["directional"], bool):
                    raise RuntimeError(
                        f"invalid shape in {path}: {name!r} directional must be true or false"
                    )
                shape["directional"] = value["directional"]
            if "path" not in shape and "file" not in shape:
                raise RuntimeError(
                    f"invalid shape in {path}: {name!r} needs a 'path' or 'file'"
                )
            config[section][key] = shape
        return

    raise RuntimeError(f"unknown config section: {section!r}")


def parse_size(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid size: {text!r}")
    if not math.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError("size must be a positive number")
    return value


class Config:
    """The effective colour/size/group configuration."""

    def __init__(self, paths: Optional[RuntimePaths] = None) -> None:
        self.paths = paths or RuntimePaths()
        self.data: dict[str, Any] = json_copy(DEFAULT_CONFIG)

    @property
    def colors(self) -> dict[str, Any]:
        return self.data.get("colors", {})

    @property
    def sizes(self) -> dict[str, Any]:
        return self.data.get("sizes", {})

    @property
    def groups(self) -> dict[str, Any]:
        return self.data.get("groups", {})

    @property
    def behavior(self) -> dict[str, Any]:
        return self.data.get("behavior", {})

    @property
    def shapes(self) -> dict[str, Any]:
        return self.data.get("shapes", {})

    @property
    def exit_on_any_key(self) -> bool:
        return bool(self.behavior.get("exit_on_any_key", True))

    def load(self) -> dict[str, Any]:
        """Load split config files over the built-in defaults.

        Colours, sizes, groups and behaviour are read from disk. Starting
        values are built into the program, and the current selection lives in
        settings.json.
        """
        config = json_copy(DEFAULT_CONFIG)

        legacy = self.paths.legacy_config_path()
        if os.path.exists(legacy):
            data = read_json_object(legacy, "config")
            for section in CONFIG_SECTIONS:
                value = data.get(section)
                if value is not None:
                    if not isinstance(value, dict):
                        raise RuntimeError(
                            f"invalid config {legacy}: {section!r} must be an object"
                        )
                    merge_config_section(config, section, value, legacy)

        for section in CONFIG_SECTIONS:
            path = self.paths.config_path(section)
            if os.path.exists(path):
                data = read_json_object(path, f"{section} config")
                merge_config_section(config, section, data, path)

        self.data = config
        return config

    def set_behavior(self, key: str, value: bool) -> None:
        """Update one behaviour option and write behavior.json."""
        if key not in DEFAULT_CONFIG["behavior"]:
            raise ValueError(f"unknown behavior option: {key!r}")
        if not isinstance(value, bool):
            raise ValueError(f"behavior option {key!r} must be true or false")
        self.data.setdefault("behavior", {})[key] = value
        write_json(self.paths.config_path("behavior"), self.data["behavior"])

    def init(self) -> list[str]:
        """Create the split config files, migrating a legacy config.json."""
        messages: list[str] = []
        legacy = self.paths.legacy_config_path()

        if os.path.exists(legacy):
            effective = self.load()
            for section in CONFIG_SECTIONS:
                path = self.paths.config_path(section)
                write_json(path, effective[section])
                messages.append(f"wrote {path}")

            backup = f"{legacy}.legacy"
            if os.path.exists(backup):
                backup = f"{backup}.{int(time.time())}"
            os.replace(legacy, backup)
            messages.append(f"moved {legacy} to {backup}")
            self._init_shape_files(messages)
            return messages

        for section in CONFIG_SECTIONS:
            path = self.paths.config_path(section)
            if os.path.exists(path):
                messages.append(f"kept {path}")
            else:
                write_json(path, self.bundled_section(section))
                messages.append(f"wrote {path}")
        self._init_shape_files(messages)
        return messages

    def _init_shape_files(self, messages: list[str]) -> None:
        """Copy bundled SVG shape files when missing."""
        source_dir = os.path.join(bundled_config_dir(), "shapes")
        if not os.path.isdir(source_dir):
            return
        target_dir = os.path.join(self.paths.config_dir(), "shapes")
        self.paths.ensure_private_dir(target_dir)
        for name in sorted(os.listdir(source_dir)):
            if not name.lower().endswith(".svg"):
                continue
            source = os.path.join(source_dir, name)
            target = os.path.join(target_dir, name)
            if os.path.exists(target):
                continue
            try:
                with open(source, "r", encoding="utf-8") as handle:
                    content = handle.read()
                temporary = f"{target}.tmp.{os.getpid()}"
                with open(temporary, "w", encoding="utf-8") as handle:
                    handle.write(content)
                os.chmod(temporary, 0o600)
                os.replace(temporary, target)
                messages.append(f"wrote {target}")
            except OSError:
                continue

    @staticmethod
    def _empty_section(section: str) -> dict[str, Any]:
        return {}

    def bundled_section(self, section: str) -> Any:
        """Read a tracked config file, falling back to the built-in defaults."""
        path = os.path.join(bundled_config_dir(), CONFIG_FILENAMES[section])
        if os.path.exists(path):
            data = read_json_object(path, f"{section} config")
            probe = {section: self._empty_section(section)}
            merge_config_section(probe, section, data, path)
            return probe[section]
        return json_copy(DEFAULT_CONFIG[section])

    def resolve_colour(self, value: object) -> Colour:
        return Colour.resolve(value, self.colors)

    def resolve_size(self, value: object) -> tuple[float, str]:
        text = str(value).strip()
        sizes = self.sizes
        if text in sizes:
            return parse_size(str(sizes[text])), text
        return parse_size(text), text

    def tool_values(self, tool: str, settings: "Settings") -> dict[str, Any]:
        values = settings.data.get(tool, {})
        size_default = {
            "pen": "thin",
            "eraser": "eraser",
            "text": "text",
            "shape": "thin",
        }[tool]
        size, size_name = self.resolve_size(values.get("size", size_default))

        if tool == "eraser":
            return {
                "size": size,
                "size_name": size_name,
                "size_px": size,
            }

        colour = self.resolve_colour(values.get("color", "red"))
        result: dict[str, Any] = {
            "color": colour.rgba,
            "color_name": colour.name,
            "color_hex": colour.hex,
            "size": size,
            "size_name": size_name,
            "size_px": size,
        }
        if tool == "text":
            result.update(
                {
                    "font": str(values.get("font", DEFAULT_FONT)),
                    "bold": bool(values.get("bold", False)),
                    "italic": bool(values.get("italic", False)),
                }
            )
        elif tool == "shape":
            result["filled"] = bool(values.get("filled", False))
        return result

    def current(self, settings: "Settings") -> dict[str, dict[str, Any]]:
        data: dict[str, dict[str, Any]] = {}
        for tool in ("pen", "eraser", "text", "shape"):
            values = self.tool_values(tool, settings)
            item: dict[str, Any] = {
                "color": values.get("color_name"),
                "color_hex": values.get("color_hex"),
                "size": values["size_name"],
                "size_px": values["size_px"],
            }
            if tool == "text":
                item.update(
                    {
                        "font": values.get("font", DEFAULT_FONT),
                        "bold": values.get("bold", False),
                        "italic": values.get("italic", False),
                    }
                )
            elif tool == "shape":
                item["filled"] = bool(values.get("filled", False))
            data[tool] = item
        return data


def default_settings() -> dict[str, dict[str, Any]]:
    defaults = DEFAULT_CONFIG["defaults"]
    pen = defaults.get("pen", {})
    eraser = defaults.get("eraser", {})
    text = defaults.get("text", {})
    shape = defaults.get("shape", {})
    return {
        "pen": {
            "color": pen.get("color", "red"),
            "size": pen.get("size", "thin"),
        },
        "eraser": {
            "size": eraser.get("size", "eraser"),
        },
        "text": {
            "color": text.get("color", "red"),
            "size": text.get("size", "text"),
            "font": text.get("font", DEFAULT_FONT),
            "bold": bool(text.get("bold", False)),
            "italic": bool(text.get("italic", False)),
        },
        "shape": {
            "color": shape.get("color", "red"),
            "size": shape.get("size", "thin"),
            "filled": bool(shape.get("filled", False)),
        },
    }


class Settings:
    """Current selections, persisted separately from the alias config."""

    def __init__(self, paths: Optional[RuntimePaths] = None) -> None:
        self.paths = paths or RuntimePaths()
        self.data = default_settings()

    @classmethod
    def load(cls, paths: Optional[RuntimePaths] = None) -> "Settings":
        settings = cls(paths)
        path = settings.paths.settings_path()
        if not os.path.exists(path):
            return settings
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return settings
        if not isinstance(data, dict):
            return settings
        for tool in ("pen", "eraser", "text", "shape"):
            stored = data.get(tool)
            if isinstance(stored, dict):
                for key in settings.data[tool]:
                    if key in stored and isinstance(
                        stored[key], (str, int, float, bool)
                    ):
                        settings.data[tool][key] = stored[key]
        return settings

    def save(self) -> None:
        write_json(self.paths.settings_path(), self.data)

    def set(self, tool: str, field: str, value: Any) -> None:
        self.data.setdefault(tool, {})[field] = value


__all__ = [
    "Config",
    "Settings",
    "default_settings",
    "json_copy",
    "merge_config_section",
    "parse_size",
    "read_json_object",
    "write_json",
]
