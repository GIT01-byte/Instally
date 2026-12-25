"""Проверка обновлений Instally через GitHub Releases API."""

from __future__ import annotations

import json
import platform
import re
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

try:
    from version import __version__
except ImportError:  # fallback, если запуск не из src/app
    __version__ = "0.9.0"

GITHUB_REPO = "GIT01-byte/Instally"
LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
REQUEST_TIMEOUT = 10


def get_current_version() -> str:
    return __version__


def _parse_version(tag: str) -> tuple[int, int, int]:
    """'v1.2.3-beta' -> (1, 2, 3). Нечисловые суффиксы игнорируются."""
    if not tag:
        return (0, 0, 0)
    tag = tag.strip().lstrip("vV")
    m = re.match(r"(\d+(?:\.\d+)*)", tag)
    if not m:
        return (0, 0, 0)
    parts = [int(x) for x in m.group(1).split(".")]
    while len(parts) < 3:
        parts.append(0)
    return (parts[0], parts[1], parts[2])


def _select_asset(assets: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Выбрать подходящий ассет под текущую ОС и архитектуру."""
    if not assets:
        return None

    plat = sys.platform
    machine = platform.machine().lower()

    def _name(asset: dict[str, Any]) -> str:
        return str(asset.get("name", "")).lower()

    candidates: list[dict[str, Any]] = []

    if plat == "win32":
        candidates = [
            a for a in assets if _name(a).endswith(".exe") or "win" in _name(a)
        ]
    elif plat.startswith("linux"):
        if machine in ("aarch64", "arm64"):
            candidates = [
                a for a in assets if "aarch64" in _name(a) or "arm64" in _name(a)
            ]
        else:
            candidates = [
                a for a in assets if "x86_64" in _name(a) or "amd64" in _name(a)
            ]
        if not candidates:
            candidates = [a for a in assets if "linux" in _name(a)]
    elif plat == "darwin":
        candidates = [
            a
            for a in assets
            if "mac" in _name(a) or "darwin" in _name(a) or _name(a).endswith(".zip")
        ]

    if candidates:
        return candidates[0]
    return None


def check_for_updates() -> Dict[str, Any]:
    """Вернуть словарь с результатом проверки обновлений.

    status: 'ok' | 'error'
    is_newer: bool
    current, latest, tag_name, published_at, html_url, body,
    asset_url, asset_name, error
    """
    current = get_current_version()
    result: Dict[str, Any] = {
        "status": "error",
        "current": current,
        "latest": current,
        "tag_name": "",
        "is_newer": False,
        "published_at": "",
        "html_url": "",
        "body": "",
        "asset_url": "",
        "asset_name": "",
        "error": None,
    }

    req = urllib.request.Request(
        LATEST_RELEASE_API,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"Instally/{current} (update-checker)",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 403:
            result["error"] = "Превышен лимит запросов к GitHub API. Попробуйте позже."
        elif e.code == 404:
            result["error"] = "Релизы не найдены или репозиторий недоступен."
        else:
            result["error"] = f"GitHub API вернул ошибку {e.code}."
        return result
    except TimeoutError as e:
        result["error"] = f"Таймаут соединения с GitHub: {e}"
        return result
    except urllib.error.URLError as e:
        result["error"] = f"Нет доступа к GitHub: {e.reason}"
        return result
    except OSError as e:
        result["error"] = f"Ошибка соединения с GitHub: {e}"
        return result
    except Exception as e:
        result["error"] = f"Ошибка проверки обновлений: {e}"
        return result

    tag_name = str(payload.get("tag_name", "") or "")
    latest = tag_name.lstrip("vV") or current
    is_newer = _parse_version(tag_name) > _parse_version(current)

    asset = _select_asset(payload.get("assets") or [])

    result.update(
        {
            "status": "ok",
            "latest": latest,
            "tag_name": tag_name,
            "is_newer": is_newer,
            "published_at": str(payload.get("published_at", "") or ""),
            "html_url": str(payload.get("html_url", "") or ""),
            "body": str(payload.get("body", "") or ""),
            "asset_url": (
                str(asset.get("browser_download_url", "") or "") if asset else ""
            ),
            "asset_name": str(asset.get("name", "") or "") if asset else "",
        }
    )
    return result
