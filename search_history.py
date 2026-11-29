"""Search history manager."""

import json
import os
import threading
import time

from config import OUTPUT_DIR

HISTORY_FILE = os.path.join(OUTPUT_DIR, ".search_history.json")
MAX_HISTORY_ENTRIES = 100  # keep last N searches

_lock = threading.Lock()
_cache: list[dict] | None = None
# Отпечаток файла, из которого собран кэш. Поиск в exe-сборке идёт в
# дочернем процессе: историю пишет он, а Flask-процесс держит свой кэш.
# Без проверки отпечатка родитель навсегда запоминал пустой список,
# загруженный при старте, и «История» оставалась пустой до перезапуска.
_cache_sig: tuple | None = None


def _file_sig() -> tuple:
    """Путь, время изменения и размер файла истории.

    Размер в отпечатке не лишний: атомарная замена на файловых системах с
    грубым mtime всё равно меняет размер, а путь отделяет временные файлы
    тестов друг от друга.
    """
    try:
        st = os.stat(HISTORY_FILE)
        return (HISTORY_FILE, st.st_mtime_ns, st.st_size)
    except OSError:
        return (HISTORY_FILE, None, None)


def _as_list(value) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _as_number(value, default=0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _clean_entry(entry) -> dict | None:
    """Привести запись к форме, на которую рассчитывает интерфейс.

    История может быть от старой версии или отредактирована вручную: одна
    запись без массивов городов/запросов раньше роняла весь список.
    """
    if not isinstance(entry, dict):
        return None
    out = dict(entry)
    out["run_id"] = str(out.get("run_id") or "")
    out["timestamp"] = _as_number(out.get("timestamp"))
    out["queries"] = _as_list(out.get("queries"))
    out["cities"] = _as_list(out.get("cities"))
    out["social_mode"] = str(out.get("social_mode") or "")
    out["results_count"] = int(_as_number(out.get("results_count")))
    out["files"] = _as_list(out.get("files"))
    out["elapsed_sec"] = round(_as_number(out.get("elapsed_sec")), 1)
    out["status"] = str(out.get("status") or "")
    return out


def _load() -> list[dict]:
    """Load history from disk, refreshing the cache seen by other processes."""
    global _cache, _cache_sig
    sig = _file_sig()
    if _cache is not None and sig == _cache_sig:
        return _cache
    data: list[dict] = []
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, list):
                data = [cleaned for item in loaded
                        if (cleaned := _clean_entry(item)) is not None]
        except Exception:
            pass
    _cache = data
    _cache_sig = sig
    return _cache


def _save() -> None:
    """Save history to disk."""
    global _cache_sig
    if _cache is None:
        return
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    tmp = HISTORY_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(_cache, f, ensure_ascii=False, indent=2)
    os.replace(tmp, HISTORY_FILE)
    _cache_sig = _file_sig()


def add_entry(
    run_id: str,
    queries: list[str],
    cities: list[str],
    social_mode: str = "all",
    results_count: int = 0,
    files: list[str] | None = None,
    elapsed_sec: float = 0,
    status: str = "completed",
) -> None:
    """Add a new entry to search history."""
    global _cache
    with _lock:
        history = _load()
        entry = {
            "run_id": run_id,
            "timestamp": time.time(),
            "queries": queries,
            "cities": cities,
            "social_mode": social_mode,
            "results_count": results_count,
            "files": files or [],
            "elapsed_sec": round(elapsed_sec, 1),
            "status": status,
        }
        # Insert at beginning (newest first)
        history.insert(0, entry)
        # Trim to max size
        if len(history) > MAX_HISTORY_ENTRIES:
            history = history[:MAX_HISTORY_ENTRIES]
        _cache = history
        _save()


def update_entry(run_id: str, **kwargs) -> None:
    """Update an existing entry by run_id."""
    with _lock:
        history = _load()
        for entry in history:
            if entry["run_id"] == run_id:
                entry.update(kwargs)
                break
        _save()


def get_history(limit: int = 50) -> list[dict]:
    """Get search history, newest first."""
    with _lock:
        history = _load()
        return history[:limit]


def get_entry(run_id: str) -> dict | None:
    """Get a specific entry by run_id."""
    with _lock:
        history = _load()
        for entry in history:
            if entry["run_id"] == run_id:
                return entry
        return None


def delete_entry(run_id: str) -> bool:
    """Delete an entry by run_id."""
    global _cache
    with _lock:
        history = _load()
        original_len = len(history)
        history = [e for e in history if e["run_id"] != run_id]
        if len(history) < original_len:
            _cache = history
            _save()
            return True
        return False


def clear_history() -> None:
    """Clear all history."""
    global _cache
    with _lock:
        _cache = []
        _save()


def get_stats() -> dict:
    """Get history statistics."""
    with _lock:
        history = _load()
        if not history:
            return {"total": 0, "total_results": 0, "total_time": 0}
        total_results = sum(e.get("results_count", 0) for e in history)
        total_time = sum(e.get("elapsed_sec", 0) for e in history)
        return {
            "total": len(history),
            "total_results": total_results,
            "total_time": round(total_time, 1),
        }
