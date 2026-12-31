"""Settings-side model for choosing which mapping layer the button page edits.

Three layers exist:

* ``""``            the global table (``key_bindings.json``)
* ``"msedge.exe"``  one application's patch over the global table

The model keeps a *view* of the currently edited layer so the existing button
page, editors and auto-save keep working unchanged: they still read and write one
bindings document, they just read a merged view when an application is selected.
Persisting an application layer reduces the edited document back to a patch by
diffing against the global table, so untouched buttons keep following the global
value.
"""

from __future__ import annotations

from typing import Dict, List

from . import app_bindings, config, foreground_app, remote_selection


def initialize(ui) -> None:
    ui._mapping_target_id = ""
    ui._app_bindings_path = config.app_bindings_path(ui._config_root)
    ui._app_bindings_problem = ""
    ui._app_bindings = _load_document(ui)
    ui._mapping_view_bindings = ui._bindings
    ui._mapping_target_rows = []
    refresh_targets(ui)


def _load_document(ui) -> dict:
    try:
        document = app_bindings.load(ui._app_bindings_path)
    except app_bindings.AppBindingsError as exc:
        ui._app_bindings_problem = str(exc)
        try:
            ui._set_error_message(f"逐应用按键映射未能读取：{exc}", ui._BUTTONS_PAGE_INDEX)
        except Exception:  # noqa: BLE001 - status plumbing must not fail init
            pass
        return app_bindings.empty_document()
    ui._app_bindings_problem = ""
    return document


def device_key(ui) -> str:
    try:
        return remote_selection.active_key(ui._config) or ""
    except Exception:  # noqa: BLE001 - an unreadable selection means "unbound"
        return ""


def target_id(ui) -> str:
    return getattr(ui, "_mapping_target_id", "") or ""


def is_application_target(ui) -> bool:
    return bool(target_id(ui))


def view_bindings(ui) -> dict:
    """What the button page should display and edit right now."""

    target = target_id(ui)
    if not target:
        return ui._bindings
    row = app_bindings.app_row(ui._app_bindings, device_key(ui), target)
    if not isinstance(row, dict):
        return ui._bindings
    if not bool(row.get("enabled", True)):
        # A disabled application behaves exactly like the global table, so the
        # editor must show the global values rather than its frozen patch.
        return ui._bindings
    return app_bindings.merge_bindings(ui._bindings, row)


def refresh_targets(ui) -> None:
    key = device_key(ui)
    rows: List[dict] = [{
        "id": "",
        "label": "全局（所有应用）",
        "kind": "global",
        "executable": "",
        "enabled": True,
        "overrides": 0,
    }]
    for app_id, row in sorted(app_bindings.records_for(ui._app_bindings, key).items()):
        if not isinstance(row, dict):
            continue
        rows.append({
            "id": app_id,
            "label": str(row.get("display_name") or app_id),
            "kind": "app",
            "executable": app_id,
            "enabled": bool(row.get("enabled", True)),
            "overrides": app_bindings.override_count(row),
        })
    ui._mapping_target_rows = rows
    ui._mapping_view_bindings = view_bindings(ui)
    ui.mappingTargetsChanged.emit()


def label_for(ui, target) -> str:
    for row in getattr(ui, "_mapping_target_rows", ()) or ():
        if row.get("id") == target:
            return str(row.get("label") or row.get("executable") or target)
    return str(target)


def target_label(ui) -> str:
    target = target_id(ui)
    return label_for(ui, target) if target else "全局（所有应用）"


def target_override_count(ui) -> int:
    target = target_id(ui)
    if not target:
        return 0
    row = app_bindings.app_row(ui._app_bindings, device_key(ui), target)
    return app_bindings.override_count(row) if isinstance(row, dict) else 0


def running_rows() -> List[dict]:
    """Applications that currently have a window, for the "add" picker."""

    try:
        apps = foreground_app.running_window_apps()
    except OSError:
        return []
    rows: List[dict] = []
    for row in apps:
        executable = str(row.get("executable") or "")
        if not app_bindings.valid_app_id(executable):
            continue
        title = str(row.get("title") or "").strip()
        rows.append({
            "id": executable,
            "executable": executable,
            "label": _pretty_name(executable),
            "title": title[:80],
        })
    return rows


def _pretty_name(executable: str) -> str:
    stem = executable[:-4] if executable.endswith(".exe") else executable
    return stem[:1].upper() + stem[1:] if stem else executable


def configured_rows(ui) -> List[dict]:
    """Chips under the target bar: the global layer first, then touched apps.

    The global layer is pinned first and can never be removed - it is where most
    editing happens, so it should not hide behind the picker. An application
    appears only after at least one of its keys was changed; the one currently
    being edited is always listed, otherwise adding one and not changing a key
    yet would make it vanish mid-edit.
    """

    rows: List[dict] = [{
        "id": "",
        "kind": "global",
        "label": "全局设定",
        "overrides": 0,
        "enabled": True,
        "removable": False,
    }]
    document = getattr(ui, "_app_bindings", None)
    if not isinstance(document, dict):
        return rows
    current = target_id(ui)
    apps: List[dict] = []
    for app_id, row in app_bindings.records_for(document, device_key(ui)).items():
        if not isinstance(row, dict):
            continue
        count = app_bindings.override_count(row)
        if not count and app_id != current:
            continue
        apps.append({
            "id": app_id,
            "kind": "app",
            "label": str(row.get("display_name") or app_id),
            "overrides": count,
            "enabled": bool(row.get("enabled", True)),
            "removable": True,
        })
    apps.sort(key=lambda entry: (entry["label"].casefold(), entry["id"]))
    return rows + apps


def picker_rows(ui) -> List[dict]:
    """Everything the picker lists: global, configured apps, then running apps."""

    key = device_key(ui)
    rows: List[dict] = [{
        "id": "",
        "kind": "global",
        "label": "全局（所有应用）",
        "executable": "",
        "detail": "所有应用共用这一套映射",
        "configured": True,
        "enabled": True,
        "overrides": 0,
    }]
    configured = app_bindings.records_for(ui._app_bindings, key)
    for app_id, row in sorted(configured.items()):
        if not isinstance(row, dict):
            continue
        count = app_bindings.override_count(row)
        enabled = bool(row.get("enabled", True))
        detail = "已关闭，前台是它时仍用全局" if not enabled else (
            f"单独覆盖 {count} 项" if count else "跟随全局，尚未单独设置"
        )
        rows.append({
            "id": app_id,
            "kind": "app",
            "label": str(row.get("display_name") or app_id),
            "executable": app_id,
            "detail": detail,
            "configured": True,
            "enabled": enabled,
            "overrides": count,
        })
    for row in running_rows():
        if row["id"] in configured:
            continue
        rows.append({
            "id": row["id"],
            "kind": "running",
            "label": row["label"],
            "executable": row.get("executable", row["id"]),
            "detail": row.get("title") or "正在运行",
            "configured": False,
            "enabled": True,
            "overrides": 0,
        })
    return rows


def current_foreground(ui) -> str:
    try:
        app = foreground_app.foreground_app()
    except OSError:
        return ""
    return app.executable if app is not None else ""


def bar_text(ui) -> str:
    """The text inside the 映射对象 entry button.

    The button itself carries the reminder, so there is no separate hint line
    that repeats it: global and per-application layers read the same way.
    """

    target = target_id(ui)
    tail = "点击增加其他单独设置应用映射"
    if not target:
        return f"当前映射对象：全局（所有应用），{tail}"
    return f"当前映射对象：{label_for(ui, target)}，{tail}"


def layer_hint(ui) -> str:
    """The line under the configured chips: which layer, and what is overridden.

    The "click to add another application mapping" reminder lives inside the
    映射对象 button itself (see bar_text), so this line does not repeat it.
    """

    target = target_id(ui)
    if not target:
        return "当前映射对象：全局（所有应用），所有应用共用这一套。"
    row = app_bindings.app_row(ui._app_bindings, device_key(ui), target)
    name = label_for(ui, target)
    if not isinstance(row, dict):
        return f"当前映射对象：{name}（尚未添加）。"
    if not bool(row.get("enabled", True)):
        return f"当前映射对象：{name}，独立映射已关闭，前台是它时仍用全局。"
    count = app_bindings.override_count(row)
    if not count:
        return f"当前映射对象：{name}，还没改过任何键，全部沿用全局。"
    return f"当前映射对象：{name}，已单独覆盖 {count} 项，其余沿用全局。"


def select_target(ui, target) -> dict:
    app_id = app_bindings.normalize_app_id(target)
    if app_id and not app_bindings.valid_app_id(app_id):
        return {"ok": False, "message": "这个程序不能作为映射对象。"}
    if app_id and app_bindings.app_row(ui._app_bindings, device_key(ui), app_id) is None:
        return {"ok": False, "message": "该应用尚未添加。"}
    ui._mapping_target_id = app_id
    ui._mapping_view_bindings = view_bindings(ui)
    ui._load_bindings_into_model()
    ui.mappingTargetChanged.emit()
    ui.mappingTargetsChanged.emit()
    return {"ok": True, "message": ""}


def add_target(ui, executable, display_name="") -> dict:
    if ui.configurationReadOnly:
        return {"ok": False, "message": "当前为只读模式，不能新增应用。"}
    app_id = app_bindings.normalize_app_id(executable)
    if not app_bindings.valid_app_id(app_id):
        return {"ok": False, "message": "这个程序不能作为映射对象。"}
    key = device_key(ui)
    existing = app_bindings.app_row(ui._app_bindings, key, app_id)
    if existing is None:
        name = str(display_name or "").strip() or _pretty_name(app_id)
        try:
            document = app_bindings.with_app(
                ui._app_bindings, key, app_id, {}, display_name=name,
            )
        except app_bindings.AppBindingsError as exc:
            return {"ok": False, "message": str(exc)}
        if not _persist(ui, document):
            return {"ok": False, "message": "保存失败。"}
        refresh_targets(ui)
    select_target(ui, app_id)
    return {"ok": True, "message": f"已添加 {label_for(ui, app_id)}。"}


def remove_target(ui, target) -> dict:
    if ui.configurationReadOnly:
        return {"ok": False, "message": "当前为只读模式，不能移除应用。"}
    app_id = app_bindings.normalize_app_id(target)
    if not app_id:
        return {"ok": False, "message": "全局映射不能移除。"}
    name = label_for(ui, app_id)
    document = app_bindings.without_app(ui._app_bindings, device_key(ui), app_id)
    if not _persist(ui, document):
        return {"ok": False, "message": "保存失败。"}
    if target_id(ui) == app_id:
        ui._mapping_target_id = ""
        ui._load_bindings_into_model()
        ui.mappingTargetChanged.emit()
    refresh_targets(ui)
    ui._set_status_message(
        f"已删除「{name}」的独立映射，前台是它时重新用全局。",
        ui._BUTTONS_PAGE_INDEX,
    )
    return {"ok": True, "message": f"已删除「{name}」的独立映射。"}


def set_target_enabled(ui, target, enabled) -> dict:
    if ui.configurationReadOnly:
        return {"ok": False, "message": "当前为只读模式。"}
    app_id = app_bindings.normalize_app_id(target)
    if not app_id:
        return {"ok": False, "message": "全局映射没有开关。"}
    document = app_bindings.set_enabled(
        ui._app_bindings, device_key(ui), app_id, bool(enabled),
    )
    if not _persist(ui, document):
        return {"ok": False, "message": "保存失败。"}
    refresh_targets(ui)
    return {"ok": True, "message": ""}


def reset_target(ui, target) -> dict:
    """Drop every override of one application: it follows the global table again."""

    if ui.configurationReadOnly:
        return {"ok": False, "message": "当前为只读模式。"}
    app_id = app_bindings.normalize_app_id(target)
    if not app_id:
        return {"ok": False, "message": "全局映射没有可恢复的覆盖。"}
    row = app_bindings.app_row(ui._app_bindings, device_key(ui), app_id)
    if row is None:
        return {"ok": False, "message": "该应用尚未添加。"}
    trimmed = {
        key: value for key, value in row.items()
        if key not in app_bindings.OVERRIDE_FIELDS
    }
    try:
        document = app_bindings.with_app(
            ui._app_bindings, device_key(ui), app_id, trimmed,
        )
    except app_bindings.AppBindingsError as exc:
        return {"ok": False, "message": str(exc)}
    if not _persist(ui, document):
        return {"ok": False, "message": "保存失败。"}
    if target_id(ui) == app_id:
        ui._mapping_view_bindings = view_bindings(ui)
        ui._load_bindings_into_model()
    refresh_targets(ui)
    return {"ok": True, "message": f"{label_for(ui, app_id)} 已恢复为跟随全局。"}


def store_application_view(ui, full_bindings: dict) -> bool:
    """Reduce an edited full document to a patch and persist it."""

    target = target_id(ui)
    if not target:
        return False
    if ui.configurationReadOnly:
        return False
    key = device_key(ui)
    row = app_bindings.app_row(ui._app_bindings, key, target)
    if row is None:
        return False
    patch = app_bindings.diff_bindings(ui._bindings, full_bindings)
    trimmed: Dict[str, object] = {
        field: row[field] for field in ("display_name", "enabled") if field in row
    }
    for field in app_bindings.OVERRIDE_FIELDS:
        if field in patch:
            trimmed[field] = patch[field]
    try:
        document = app_bindings.with_app(ui._app_bindings, key, target, trimmed)
    except app_bindings.AppBindingsError:
        return False
    if not _persist(ui, document):
        return False
    ui._mapping_view_bindings = view_bindings(ui)
    refresh_targets(ui)
    return True


def _persist(ui, document: dict) -> bool:
    try:
        app_bindings.save(ui._app_bindings_path, document)
    except (app_bindings.AppBindingsError, OSError) as exc:
        ui._set_error_message(
            f"保存逐应用按键映射失败：{exc}", ui._BUTTONS_PAGE_INDEX,
        )
        return False
    ui._app_bindings = document
    refresh_targets(ui)
    return True
