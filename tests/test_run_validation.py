# -*- coding: utf-8 -*-
"""Валидация JSON на маршрутах запуска и выгрузки.

Раньше тело-массив или `queries: "кафе"` приводили к 500 или к поиску по
отдельным буквам: маршрут ждал список, но не проверял форму. Здесь закреплено,
что кривое тело — это понятная ошибка 400, а строка понимается как одно
значение, а не как последовательность символов.
"""
from flask import Flask

import run_manager as run_manager_mod
from routes import api as api_mod
from routes import parser as parser_mod


def _parser_client(monkeypatch):
    app = Flask(__name__)
    app.register_blueprint(parser_mod.bp)
    entry = {"id": "test-run", "active": True}
    started = []
    monkeypatch.setattr(run_manager_mod.run_manager, "active_run_id", lambda: None)
    monkeypatch.setattr(run_manager_mod.run_manager, "new_run", lambda: entry)
    monkeypatch.setattr(run_manager_mod.run_manager, "start_process",
                        lambda e: started.append(e))
    return app.test_client(), entry, started


def test_string_query_and_city_are_single_values(monkeypatch):
    client, entry, started = _parser_client(monkeypatch)
    data = client.post("/run", json={"queries": "кафе", "cities": "Москва"}).get_json()
    assert data["ok"] is True
    assert entry["params"]["queries"] == ["кафе"]
    assert entry["params"]["cities"] == ["Москва"]
    assert started == [entry], "запуск должен начаться с нормализованными полями"


def test_array_body_is_a_clear_400_not_a_crash(monkeypatch):
    client, _entry, started = _parser_client(monkeypatch)
    response = client.post("/run", json=["кафе"])
    assert response.status_code == 400
    assert "запрос" in response.get_json()["error"]
    assert started == []


def test_null_queries_is_a_clear_400(monkeypatch):
    client, _entry, started = _parser_client(monkeypatch)
    response = client.post("/run", json={"queries": None, "cities": ["Москва"]})
    assert response.status_code == 400
    assert started == []


def test_export_rejects_non_array_rows_instead_of_crashing():
    app = Flask(__name__)
    app.register_blueprint(api_mod.bp)
    client = app.test_client()
    response = client.post("/export-filtered", json={"rows": "не массив"})
    assert response.status_code == 400
    assert "rows" in response.get_json()["error"]


def test_reviewed_with_array_body_is_a_400():
    app = Flask(__name__)
    app.register_blueprint(api_mod.bp)
    client = app.test_client()
    response = client.post("/reviewed", json=["https://example.com"])
    assert response.status_code == 400
