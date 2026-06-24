"""
HTTP client for Korvix3D bridge control-plane communication.

Reads the desktop app's HTTP server port from {shared_folder}/korvix3d_server.json
and provides three lightweight calls:
  - check_creator_status() -> (is_creator: bool, success: bool)
  - register_instance(instance_data: dict) -> bool
  - send_heartbeat(instance_id: str, software: str, version: str) -> bool

All calls are loopback-only (127.0.0.1) with a short timeout.
On any failure the caller receives (False, False) or False — never an exception.
"""

import json
import os
import time

_HTTP_TIMEOUT = 5  # seconds — loopback should be near-instant
_SERVER_INFO_FILENAME = "korvix3d_server.json"

# Simple in-process cache so we don't re-read the file on every heartbeat.
_cached_port: int | None = None
_cached_port_mtime: float = 0.0


def _get_server_port(shared_folder: str) -> int | None:
    """Read HTTP port from korvix3d_server.json, with mtime-based cache."""
    global _cached_port, _cached_port_mtime

    info_path = os.path.join(shared_folder, _SERVER_INFO_FILENAME)
    try:
        mtime = os.path.getmtime(info_path)
    except OSError:
        return None

    if _cached_port is not None and mtime == _cached_port_mtime:
        return _cached_port

    try:
        with open(info_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        port = int(data.get("http_port", 0))
        if 1024 <= port <= 65535:
            _cached_port = port
            _cached_port_mtime = mtime
            return port
    except Exception:
        pass

    return None


def _base_url(shared_folder: str) -> str | None:
    port = _get_server_port(shared_folder)
    if port is None:
        return None
    return f"http://127.0.0.1:{port}"


def check_creator_status(shared_folder: str) -> tuple[bool, bool]:
    """
    Ask the desktop app whether the logged-in user has the Creator role.

    Returns:
        (is_creator, success) — success=False means the call failed (desktop
        not running, port not found, timeout, etc.).  Callers should fall back
        to the file-based check when success=False.
    """
    try:
        import requests as _requests
    except ImportError:
        return False, False

    base = _base_url(shared_folder)
    if base is None:
        return False, False

    try:
        resp = _requests.get(
            f"{base}/bridge/creator-status",
            timeout=_HTTP_TIMEOUT,
            headers={"Host": f"127.0.0.1:{_get_server_port(shared_folder)}"},
        )
        if resp.status_code == 200:
            data = resp.json()
            return bool(data.get("is_creator", False)), True
    except Exception:
        pass

    return False, False


def register_instance(shared_folder: str, instance_data: dict) -> bool:
    """
    POST instance registration data to the desktop app.
    Returns True on success, False on any failure.
    """
    try:
        import requests as _requests
    except ImportError:
        return False

    base = _base_url(shared_folder)
    if base is None:
        return False

    try:
        resp = _requests.post(
            f"{base}/bridge/register",
            json=instance_data,
            timeout=_HTTP_TIMEOUT,
            headers={"Host": f"127.0.0.1:{_get_server_port(shared_folder)}"},
        )
        return resp.status_code == 200
    except Exception:
        return False


def send_heartbeat(shared_folder: str, instance_id: str, software: str, version: str) -> bool:
    """
    POST a heartbeat to the desktop app.
    Returns True on success, False on any failure.
    """
    try:
        import requests as _requests
    except ImportError:
        return False

    base = _base_url(shared_folder)
    if base is None:
        return False

    try:
        resp = _requests.post(
            f"{base}/bridge/heartbeat",
            json={"instance_id": instance_id, "software": software, "version": version},
            timeout=_HTTP_TIMEOUT,
            headers={"Host": f"127.0.0.1:{_get_server_port(shared_folder)}"},
        )
        return resp.status_code == 200
    except Exception:
        return False
