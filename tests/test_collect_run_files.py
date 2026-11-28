"""Прогон собирает файлы из raw/processed, а не только из корня output/.

Именно из этого списка раньше заполнялась история: корневой обход давал пустой
список, и карточка писала «нет файлов», хотя результаты лежали в подпапках.
"""
import os
import time

from yandex_maps_parser import runner, state


def _write(path, text="[]"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_collects_files_from_raw_and_processed_as_relative_paths(monkeypatch, tmp_path):
    root = tmp_path / "output"
    raw = root / "raw"
    proc = root / "processed"
    for d in (raw, proc / "json", proc / "excel"):
        d.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(state, "RESULTS_DIR", str(root))
    monkeypatch.setattr(state, "OUTPUT_DIR", str(root))
    monkeypatch.setattr(state, "RAW_DIR", str(raw))
    monkeypatch.setattr(state, "PROCESSED_DIR", str(proc))

    old = _write(raw / "raw_2026-10-01_10-00_старый.json")
    old_time = time.time() - 60
    os.utime(old, (old_time, old_time))

    started_at = time.time() - 5
    _write(raw / "raw_2026-11-01_16-30_автомойка_ярославль.json")
    _write(proc / "json" / "автомойка_ярославль_filtered.json")
    _write(proc / "excel" / "автомойка_ярославль_filtered.xlsx", "")
    _write(raw / "_hidden.json")
    _write(raw / "~$lock.xlsx")
    _write(raw / "notes.txt")

    files = runner._collect_run_files(started_at)

    assert files == [
        "raw/raw_2026-11-01_16-30_автомойка_ярославль.json",
        "processed/excel/автомойка_ярославль_filtered.xlsx",
        "processed/json/автомойка_ярославль_filtered.json",
    ]
