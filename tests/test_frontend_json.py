"""Итоговый JSON для таблицы: processed важнее raw.

После этапа 2 прогон отдаёт и сырые, и обработанные файлы. Если смешать их,
снятые фильтрами записи вернутся в таблицу; если обработанный файл пуст,
нельзя оставлять старый результат на диске.
"""
import json

from yandex_maps_parser.exporters import write_frontend_json


def _rec(name):
    return {"name": name, "city": "Уфа", "query": "кафе",
            "yandex_maps_url": f"https://yandex.ru/maps/org/{name}"}


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def test_processed_files_win_over_raw_so_filters_survive(tmp_path):
    raw = tmp_path / "raw" / "raw_2026-11-01_16-30_кафе_уфа.json"
    processed = tmp_path / "processed" / "json" / "кафе_уфа_filtered.json"
    _write(raw, [_rec("сырой"), _rec("оставили")])
    _write(processed, [_rec("оставили")])

    name = write_frontend_json(["raw/raw_2026-11-01_16-30_кафе_уфа.json",
                                "processed/json/кафе_уфа_filtered.json"], str(tmp_path))

    assert name == "_results_for_frontend.json"
    rows = json.loads((tmp_path / name).read_text(encoding="utf-8"))
    assert [r["name"] for r in rows] == ["оставили"]


def test_empty_filtered_result_replaces_stale_frontend_file(tmp_path):
    stale = tmp_path / "_results_for_frontend.json"
    _write(stale, [_rec("прошлый прогон")])
    _write(tmp_path / "processed" / "json" / "кафе_уфа_filtered.json", [])

    name = write_frontend_json(["processed/json/кафе_уфа_filtered.json"], str(tmp_path))

    assert name == "_results_for_frontend.json"
    assert json.loads((tmp_path / name).read_text(encoding="utf-8")) == []


def test_city_is_restored_from_a_processed_csv_name(tmp_path):
    """У CSV-выгрузки в имени есть _filtered, а города в записях может не быть."""
    path = tmp_path / "processed" / "csv" / "кафе_уфа_filtered.csv"
    path.parent.mkdir(parents=True)
    path.write_text("Название;Яндекс.Карты\nКофейня;https://yandex.ru/maps/org/1\n",
                    encoding="utf-8")

    name = write_frontend_json(["processed/csv/кафе_уфа_filtered.csv"],
                               str(tmp_path), cities=["Уфа", "Москва"])

    rows = json.loads((tmp_path / name).read_text(encoding="utf-8"))
    assert rows[0]["city"] == "Уфа"


def test_no_sources_still_returns_none(tmp_path):
    assert write_frontend_json([], str(tmp_path)) is None
