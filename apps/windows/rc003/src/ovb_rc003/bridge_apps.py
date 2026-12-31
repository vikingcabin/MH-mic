"""Per-application button mapping resolution for the live bridge.

The bridge keeps the global table in ``_bindings`` exactly as before. This module
adds one question on top of it: "which table applies to the button press that just
arrived?" The answer is the global table, or the global table with the current
foreground application's patch applied.

Two properties matter and are easy to break:

* Reading the store must never raise into the Raw Input callback. A broken
  ``app_bindings.json`` degrades to "global only" and logs once.
* Resolution must be cheap. The foreground identity is memoised for a few tens of
  milliseconds, which covers the burst of callback queries that a single press
  produces (single/double/long-press probing) without letting a long session go
  stale.
"""

from __future__ import annotations

import time
from typing import Optional

from . import app_bindings, config, foreground_app, remote_selection

_FOREGROUND_TTL_SECONDS = 0.05


def load(bridge) -> None:
    bridge._app_bindings_path = config.app_bindings_path(bridge._config_root)
    bridge._app_bindings = app_bindings.empty_document()
    bridge._app_bindings_broken = False
    bridge._app_bindings_stamp = None
    _read(bridge, announce=True)
    _reset_cache(bridge)


def _read(bridge, *, announce: bool) -> None:
    path = bridge._app_bindings_path
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        stamp = 0
    bridge._app_bindings_stamp = stamp
    try:
        document = app_bindings.load(path)
    except app_bindings.AppBindingsError as exc:
        bridge._app_bindings = app_bindings.empty_document()
        bridge._app_bindings_broken = True
        if announce:
            bridge._logger.warning(
                "per-application mappings ignored, global mapping only: error_type=%s",
                type(exc).__name__,
            )
        return
    bridge._app_bindings = document
    bridge._app_bindings_broken = False


def _reset_cache(bridge) -> None:
    # Replace, never clear: a reader on the input thread may hold the old dict.
    bridge._app_effective_cache = {}
    bridge._app_foreground_at = 0.0
    bridge._app_foreground_id = ""
    try:
        bridge._app_device_key = remote_selection.active_key(bridge._config) or ""
    except Exception:  # noqa: BLE001 - keep the last known key on bad settings
        bridge._app_device_key = getattr(bridge, "_app_device_key", "") or ""


def refresh(bridge) -> None:
    """Called whenever the global bindings document or device selection changes."""

    _reset_cache(bridge)


def reload_if_changed(bridge) -> bool:
    """Pick up edits to the override store; returns True when it was reloaded."""

    path = getattr(bridge, "_app_bindings_path", None)
    if path is None:
        return False
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        stamp = 0
    if stamp == getattr(bridge, "_app_bindings_stamp", None):
        return False
    _read(bridge, announce=True)
    _reset_cache(bridge)
    return True


def _foreground_id(bridge) -> str:
    now = time.monotonic()
    if now - getattr(bridge, "_app_foreground_at", 0.0) < _FOREGROUND_TTL_SECONDS:
        return getattr(bridge, "_app_foreground_id", "")
    try:
        app = foreground_app.foreground_app()
    except OSError:
        app = None
    bridge._app_foreground_id = app.executable if app is not None else ""
    bridge._app_foreground_at = now
    return bridge._app_foreground_id


def effective_bindings(bridge) -> dict:
    """The bindings document that governs the button press arriving right now."""

    bindings = bridge._bindings
    app_id = _foreground_id(bridge)
    if not app_id:
        return bindings
    key = getattr(bridge, "_app_device_key", "") or ""
    row = app_bindings.app_row(getattr(bridge, "_app_bindings", {}), key, app_id)
    if not isinstance(row, dict) or not row.get("enabled", True):
        return bindings
    cache = getattr(bridge, "_app_effective_cache", None)
    if cache is None:
        cache = {}
        bridge._app_effective_cache = cache
    cached = cache.get((key, app_id))
    if cached is not None:
        return cached
    merged = app_bindings.merge_bindings(bindings, row)
    cache[(key, app_id)] = merged
    return merged


def current_application(bridge) -> str:
    """Foreground executable name for diagnostics and the settings page."""

    return _foreground_id(bridge)


def describe_overrides(document: dict, device_key: str) -> dict:
    """``{app_id: override_count}`` for the settings page."""

    rows = app_bindings.records_for(document, device_key)
    return {
        app_id: app_bindings.override_count(row)
        for app_id, row in rows.items()
        if isinstance(row, dict)
    }
