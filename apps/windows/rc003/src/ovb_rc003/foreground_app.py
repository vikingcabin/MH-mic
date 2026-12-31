"""Foreground application identity for per-application button mappings.

Windows exposes no stable application identity beyond the process image name, so
per-application mapping keys on the executable name (``msedge.exe``). Everything
here is read-only ctypes user32/kernel32 work done on the calling thread: no
polling loop, no background scan, no process enumeration until asked.

Two deliberate behaviours:

* The remote's own windows count as "no application". Hovering over the settings
  window must not silently adopt some other program's overlay.
* Store applications (UWP) are hosted by ``ApplicationFrameHost.exe``. When the
  foreground window belongs to the frame host, the first child window owned by a
  different process is treated as the real application.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_GW_OWNER = 4
_WS_EX_TOOLWINDOW = 0x00000080
_GWL_EXSTYLE = -20

UWP_FRAME_HOST = "applicationframehost.exe"

# Image-name prefixes that belong to this product across releases. The shipped
# executable carries the version in its name, so a prefix match is required.
_OWN_PREFIXES = ("无线麦mh-mic", "mh-mic", "remotemicrc003")


@dataclass(frozen=True)
class ForegroundApp:
    """One foreground application identity as far as mappings care."""

    pid: int
    executable: str
    path: str = ""


def _user32():
    user = ctypes.WinDLL("user32", use_last_error=True)
    user.GetForegroundWindow.restype = wintypes.HWND
    user.GetForegroundWindow.argtypes = ()
    user.GetWindowThreadProcessId.argtypes = (
        wintypes.HWND, ctypes.POINTER(wintypes.DWORD),
    )
    user.GetWindowThreadProcessId.restype = wintypes.DWORD
    user.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
    user.GetAncestor.restype = wintypes.HWND
    user.EnumChildWindows.argtypes = (wintypes.HWND, ctypes.c_void_p, wintypes.LPARAM)
    user.EnumChildWindows.restype = wintypes.BOOL
    user.EnumWindows.argtypes = (ctypes.c_void_p, wintypes.LPARAM)
    user.EnumWindows.restype = wintypes.BOOL
    user.IsWindowVisible.argtypes = (wintypes.HWND,)
    user.IsWindowVisible.restype = wintypes.BOOL
    user.GetWindow.argtypes = (wintypes.HWND, wintypes.UINT)
    user.GetWindow.restype = wintypes.HWND
    user.GetWindowLongW.argtypes = (wintypes.HWND, ctypes.c_int)
    user.GetWindowLongW.restype = ctypes.c_long
    user.GetWindowTextLengthW.argtypes = (wintypes.HWND,)
    user.GetWindowTextLengthW.restype = ctypes.c_int
    user.GetWindowTextW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
    user.GetWindowTextW.restype = ctypes.c_int
    return user


def _kernel32():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    )
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.restype = wintypes.BOOL
    return kernel


def process_image_path(pid: int) -> Optional[Path]:
    """Full executable path for a process, or None when it cannot be read.

    A process running at a higher integrity level than this one can refuse the
    query. Callers treat None as "unknown application" and fall back to the
    global mapping rather than guessing.
    """

    if pid <= 0:
        return None
    kernel = _kernel32()
    handle = kernel.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not handle:
        return None
    try:
        size = wintypes.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(size.value)
        if not kernel.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return None
        value = buffer.value
        return Path(value) if value else None
    finally:
        kernel.CloseHandle(handle)


def window_owner_pid(user, hwnd) -> int:
    if not hwnd:
        return 0
    pid = wintypes.DWORD()
    if not user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid)):
        return 0
    return int(pid.value)


def _uwp_owner_pid(user, hwnd, frame_pid: int) -> int:
    """First child window of a frame host owned by a different process."""

    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback_type
    def _collect(child, _param):  # noqa: ANN001 - ctypes callback
        owner = window_owner_pid(user, child)
        if owner and owner != frame_pid:
            found.append(owner)
            return False
        return True

    found: List[int] = []
    user.EnumChildWindows(hwnd, ctypes.cast(_collect, ctypes.c_void_p), 0)
    return found[0] if found else 0


def is_own_process(pid: int, executable: str = "") -> bool:
    if pid and pid == os.getpid():
        return True
    name = (executable or "").casefold()
    if not name:
        return False
    return any(name.startswith(prefix) for prefix in _OWN_PREFIXES)


def foreground_app() -> Optional[ForegroundApp]:
    """Current foreground application, or None for this product's own windows."""

    user = _user32()
    hwnd = user.GetForegroundWindow()
    if not hwnd:
        return None
    pid = window_owner_pid(user, hwnd)
    path = process_image_path(pid)
    if path is not None and path.name.casefold() == UWP_FRAME_HOST:
        owner = _uwp_owner_pid(user, hwnd, pid)
        if owner:
            candidate = process_image_path(owner)
            if candidate is not None:
                pid, path = owner, candidate
    if path is None:
        return None
    executable = path.name.casefold()
    if is_own_process(pid, executable):
        return None
    return ForegroundApp(pid=pid, executable=executable, path=str(path))


def running_window_apps(limit: int = 40) -> List[Dict[str, object]]:
    """Visible top-level applications, one row per executable.

    Only programs with a visible, titled, non-tool window are reported: those are
    the ones a person can actually put in front of the remote. Order follows the
    window manager's z-order, so recently used programs come first.
    """

    user = _user32()
    rows: List[Dict[str, object]] = []
    seen: set[str] = set()
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback_type
    def _collect(hwnd, _param):  # noqa: ANN001 - ctypes callback
        if len(rows) >= limit:
            return False
        if not user.IsWindowVisible(hwnd):
            return True
        if user.GetWindow(hwnd, _GW_OWNER):
            return True
        if user.GetWindowLongW(hwnd, _GWL_EXSTYLE) & _WS_EX_TOOLWINDOW:
            return True
        length = user.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        pid = window_owner_pid(user, hwnd)
        path = process_image_path(pid)
        if path is None:
            return True
        executable = path.name.casefold()
        if executable in seen or is_own_process(pid, executable):
            return True
        title = ctypes.create_unicode_buffer(length + 1)
        user.GetWindowTextW(hwnd, title, length + 1)
        seen.add(executable)
        rows.append({
            "executable": executable,
            "path": str(path),
            "title": title.value,
        })
        return True

    user.EnumWindows(ctypes.cast(_collect, ctypes.c_void_p), 0)
    return rows
