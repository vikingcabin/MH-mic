"""Per-application button mapping overrides.

The store is a patch document, not a copy of the global table: an application
record holds only the buttons that differ from the global mapping, so a button
the user never touched keeps following the global value no matter how often the
global value changes later.

Layout (schema 1)::

    {
      "schema": 1,
      "records": {
        "<device key>": {
          "apps": {
            "msedge.exe": {
              "display_name": "Microsoft Edge",
              "enabled": true,
              "bindings": {"up": {"kind": "arrow_up", "keys": []}},
              "secondary_bindings": {"up": {"long_press": {...}}},
              "combo_bindings": {"modifier": "home", "bindings": {...}}
              }
            }
          }
        }
      }
    }

Device keys match ``remote_settings``: the selection's active device key, or the
empty string for the not-yet-bound legacy slot. No device I/O happens here.
"""

from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
from typing import Dict, Optional, Tuple

SCHEMA = 1
MAX_APPS_PER_DEVICE = 64
MAX_APP_ID_LENGTH = 120
MAX_DISPLAY_NAME_LENGTH = 64

OVERRIDE_FIELDS = ("bindings", "secondary_bindings", "combo_bindings")
_ALLOWED_ROW_KEYS = frozenset({"display_name", "enabled", *OVERRIDE_FIELDS})


class AppBindingsError(ValueError):
    """Malformed store: refuse it instead of silently rewriting user data."""


def empty_document() -> dict:
    return {"schema": SCHEMA, "records": {}}


def normalize_app_id(value: object) -> str:
    """Reduce a path or image name to the lower-case executable name."""

    text = str(value or "").strip().strip('"').strip("'")
    if not text:
        return ""
    name = os.path.basename(text.replace("/", "\\"))
    return name.casefold()


def valid_app_id(value: object) -> bool:
    text = str(value or "")
    return (
        bool(text)
        and len(text) <= MAX_APP_ID_LENGTH
        and text == text.casefold()
        and "\\" not in text
        and "/" not in text
        and ":" not in text
        and text.endswith(".exe")
        and text != ".exe"
    )


def _validate_action_map(value: object, label: str) -> dict:
    if not isinstance(value, dict):
        raise AppBindingsError(f"{label}格式不正确。")
    for button_id, action in value.items():
        if not isinstance(button_id, str) or not button_id:
            raise AppBindingsError(f"{label}的按键名不正确。")
        if not isinstance(action, dict) or not isinstance(action.get("kind"), str):
            raise AppBindingsError(f"{label}的动作格式不正确。")
    return deepcopy(value)


def _validate_secondary(value: object) -> dict:
    if not isinstance(value, dict):
        raise AppBindingsError("secondary_bindings 格式不正确。")
    result: Dict[str, dict] = {}
    for button_id, triggers in value.items():
        if not isinstance(button_id, str) or not button_id:
            raise AppBindingsError("secondary_bindings 的按键名不正确。")
        if not isinstance(triggers, dict):
            raise AppBindingsError("secondary_bindings 的手势格式不正确。")
        result[button_id] = {}
        for trigger, action in triggers.items():
            if not isinstance(trigger, str) or not trigger:
                raise AppBindingsError("secondary_bindings 的手势名不正确。")
            if not isinstance(action, dict) or not isinstance(action.get("kind"), str):
                raise AppBindingsError("secondary_bindings 的动作格式不正确。")
            result[button_id][trigger] = deepcopy(action)
    return result


def _validate_combo(value: object) -> dict:
    if not isinstance(value, dict):
        raise AppBindingsError("combo_bindings 格式不正确。")
    modifier = value.get("modifier", "")
    if not isinstance(modifier, str):
        raise AppBindingsError("combo_bindings 的修饰键不正确。")
    bindings = value.get("bindings", {})
    if not isinstance(bindings, dict):
        raise AppBindingsError("combo_bindings 的按键格式不正确。")
    return {
        "modifier": modifier,
        "bindings": _validate_action_map(bindings, "combo_bindings"),
    }


def validate_row(row: object) -> dict:
    if not isinstance(row, dict):
        raise AppBindingsError("应用记录格式不正确。")
    unknown = set(row) - _ALLOWED_ROW_KEYS
    if unknown:
        raise AppBindingsError("应用记录含有未知字段。")
    result: dict = {}
    display_name = row.get("display_name", "")
    if not isinstance(display_name, str):
        raise AppBindingsError("应用名称不正确。")
    result["display_name"] = display_name.strip()[:MAX_DISPLAY_NAME_LENGTH]
    enabled = row.get("enabled", True)
    if not isinstance(enabled, bool):
        raise AppBindingsError("应用启用状态不正确。")
    result["enabled"] = enabled
    if "bindings" in row:
        result["bindings"] = _validate_action_map(row["bindings"], "bindings")
    if "secondary_bindings" in row:
        result["secondary_bindings"] = _validate_secondary(row["secondary_bindings"])
    if "combo_bindings" in row:
        result["combo_bindings"] = _validate_combo(row["combo_bindings"])
    return result


def validate(document: object) -> dict:
    if (
        not isinstance(document, dict)
        or set(document) != {"schema", "records"}
        or type(document["schema"]) is not int
        or document["schema"] != SCHEMA
        or not isinstance(document["records"], dict)
        or len(document["records"]) > 128
    ):
        raise AppBindingsError("逐应用按键映射格式不受支持。")
    records: Dict[str, dict] = {}
    for device_key, record in document["records"].items():
        if not isinstance(device_key, str) or (device_key and len(device_key) > 128):
            raise AppBindingsError("逐应用按键映射的设备标识不正确。")
        if not isinstance(record, dict) or set(record) != {"apps"}:
            raise AppBindingsError("逐应用按键映射的设备记录不正确。")
        apps = record["apps"]
        if not isinstance(apps, dict) or len(apps) > MAX_APPS_PER_DEVICE:
            raise AppBindingsError("逐应用按键映射的应用列表不正确。")
        rows: Dict[str, dict] = {}
        for app_id, row in apps.items():
            if not valid_app_id(app_id):
                raise AppBindingsError("逐应用按键映射的应用标识不正确。")
            rows[app_id] = validate_row(row)
        records[device_key] = {"apps": rows}
    return {"schema": SCHEMA, "records": records}


def load(path: Path) -> dict:
    """Read the store. A missing file is an empty store; a broken one raises."""

    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return empty_document()
    except OSError as exc:
        raise AppBindingsError(f"逐应用按键映射读取失败：{exc}") from exc
    if not raw.strip():
        return empty_document()
    try:
        document = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AppBindingsError("逐应用按键映射文件已损坏。") from exc
    return validate(document)


def save(path: Path, document: dict) -> None:
    """Persist atomically so a crash cannot leave a half-written store."""

    checked = validate(document)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(checked, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(payload.encode("utf-8"))
    os.replace(temporary, path)


def records_for(document: dict, device_key: str) -> Dict[str, dict]:
    record = document.get("records", {}).get(device_key or "", {})
    apps = record.get("apps", {})
    return apps if isinstance(apps, dict) else {}


def app_row(document: dict, device_key: str, app_id: str) -> Optional[dict]:
    return records_for(document, device_key).get(normalize_app_id(app_id))


def with_app(
    document: dict, device_key: str, app_id: str, row: dict, *,
    display_name: str = "", enabled: bool = True,
) -> dict:
    """Insert or replace one application record, returning a new document."""

    key = normalize_app_id(app_id)
    if not valid_app_id(key):
        raise AppBindingsError("应用标识不正确。")
    checked = validate(document)
    apps = checked["records"].setdefault(device_key or "", {"apps": {}})["apps"]
    if key not in apps and len(apps) >= MAX_APPS_PER_DEVICE:
        raise AppBindingsError("已配置的应用过多，请先移除不再使用的应用。")
    merged = deepcopy(row)
    merged.setdefault("display_name", display_name)
    merged.setdefault("enabled", enabled)
    apps[key] = validate_row(merged)
    return checked


def without_app(document: dict, device_key: str, app_id: str) -> dict:
    key = normalize_app_id(app_id)
    checked = validate(document)
    record = checked["records"].get(device_key or "")
    if record is not None:
        record["apps"].pop(key, None)
        if not record["apps"]:
            checked["records"].pop(device_key or "", None)
    return checked


def set_enabled(document: dict, device_key: str, app_id: str, enabled: bool) -> dict:
    key = normalize_app_id(app_id)
    checked = validate(document)
    record = checked["records"].get(device_key or "")
    if record is not None and key in record["apps"]:
        record["apps"][key]["enabled"] = bool(enabled)
    return checked


def merge_bindings(base: dict, patch: dict) -> dict:
    """Apply one application patch over the global bindings document."""

    merged = deepcopy(base) if isinstance(base, dict) else {}
    if not isinstance(patch, dict):
        return merged
    buttons = patch.get("bindings")
    if isinstance(buttons, dict) and buttons:
        target = merged.get("bindings")
        if not isinstance(target, dict):
            target = {}
            merged["bindings"] = target
        for button_id, action in buttons.items():
            if isinstance(action, dict):
                target[button_id] = deepcopy(action)
    secondary = patch.get("secondary_bindings")
    if isinstance(secondary, dict) and secondary:
        target = merged.get("secondary_bindings")
        if not isinstance(target, dict):
            target = {}
            merged["secondary_bindings"] = target
        for button_id, triggers in secondary.items():
            if not isinstance(triggers, dict):
                continue
            row = target.get(button_id)
            if not isinstance(row, dict):
                row = {}
                target[button_id] = row
            for trigger, action in triggers.items():
                if isinstance(action, dict):
                    row[trigger] = deepcopy(action)
    combo = patch.get("combo_bindings")
    if isinstance(combo, dict):
        merged["combo_bindings"] = deepcopy(combo)
    return merged


def _diff_action_map(base: dict, full: dict) -> Tuple[dict, bool]:
    changed: dict = {}
    for button_id, action in full.items():
        if base.get(button_id) != action:
            changed[button_id] = deepcopy(action)
    for button_id in base:
        if button_id not in full:
            changed[button_id] = {"kind": "disabled", "keys": []}
    return changed, bool(changed)


def _diff_secondary(base: dict, full: dict) -> dict:
    changed: Dict[str, dict] = {}
    for button_id, triggers in full.items():
        base_triggers = base.get(button_id) if isinstance(base.get(button_id), dict) else {}
        for trigger, action in (triggers or {}).items():
            if base_triggers.get(trigger) != action:
                changed.setdefault(button_id, {})[trigger] = deepcopy(action)
    for button_id, base_triggers in base.items():
        if not isinstance(base_triggers, dict):
            continue
        full_triggers = full.get(button_id) if isinstance(full.get(button_id), dict) else {}
        for trigger in base_triggers:
            if trigger not in full_triggers:
                changed.setdefault(button_id, {})[trigger] = {
                    "kind": "disabled", "keys": [],
                }
    return changed


def diff_bindings(base: dict, full: dict) -> dict:
    """Reduce a full bindings document to the patch that differs from global."""

    base = base if isinstance(base, dict) else {}
    full = full if isinstance(full, dict) else {}
    patch: dict = {}

    buttons = full.get("bindings") if isinstance(full.get("bindings"), dict) else {}
    base_buttons = base.get("bindings") if isinstance(base.get("bindings"), dict) else {}
    changed, has_changes = _diff_action_map(base_buttons, buttons)
    if has_changes:
        patch["bindings"] = changed

    secondary = (
        full.get("secondary_bindings")
        if isinstance(full.get("secondary_bindings"), dict) else {}
    )
    base_secondary = (
        base.get("secondary_bindings")
        if isinstance(base.get("secondary_bindings"), dict) else {}
    )
    changed_secondary = _diff_secondary(base_secondary, secondary)
    if changed_secondary:
        patch["secondary_bindings"] = changed_secondary

    combo = full.get("combo_bindings")
    if isinstance(combo, dict) and combo != base.get("combo_bindings"):
        patch["combo_bindings"] = deepcopy(combo)
    return patch


def override_count(row: dict) -> int:
    """How many buttons the record actually overrides, for display purposes."""

    total = 0
    buttons = row.get("bindings") if isinstance(row.get("bindings"), dict) else {}
    total += len(buttons)
    secondary = (
        row.get("secondary_bindings")
        if isinstance(row.get("secondary_bindings"), dict) else {}
    )
    total += sum(len(triggers) for triggers in secondary.values() if isinstance(triggers, dict))
    combo = row.get("combo_bindings")
    if isinstance(combo, dict) and combo.get("bindings"):
        total += len(combo.get("bindings") or {})
    return total
