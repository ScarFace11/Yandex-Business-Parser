"""История поисков: поиск по категориям и общий для двух вкладок вид списка.

Отсутствие кнопки «Применить фильтры заново» проверяет tests/test_ui_markup.py
рядом с остальной разметкой «Фильтрации результата» — здесь этот дубль не нужен.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "templates/index.html").read_text(encoding="utf-8")
HISTORY_JS = (ROOT / "static/js/11-app-init.js").read_text(encoding="utf-8")
RESULTS_JS = (ROOT / "static/js/04-results-table.js").read_text(encoding="utf-8")
STYLE = (ROOT / "static/css/12-socials-empty.css").read_text(encoding="utf-8")


def test_history_searches_by_category():
    """Категория — это запрос поиска: фильтр идёт по queries, а не по разметке."""
    assert 'id="hist-search"' in TEMPLATE
    assert 'oninput="onHistorySearchInput()"' in TEMPLATE
    assert "function onHistorySearchInput" in HISTORY_JS
    assert "(entry.queries || [])" in HISTORY_JS
    # Пустой результат объясняет следующий шаг, а не просто «ничего нет».
    assert "очистите поле, чтобы увидеть все" in HISTORY_JS


def test_history_filters_by_status_date_and_city():
    """Три фильтра рядом с поиском: статус, город и конкретный день."""
    assert 'id="hist-status"' in TEMPLATE
    assert 'id="hist-city"' in TEMPLATE
    assert 'id="hist-date"' in TEMPLATE
    assert 'id="hist-reset"' in TEMPLATE
    assert 'onchange="onHistoryFilterChange()"' in TEMPLATE
    assert '<option value="completed">Завершён</option>' in TEMPLATE
    assert '<option value="stopped">Остановлен</option>' in TEMPLATE
    assert '<option value="paused">На паузе</option>' in TEMPLATE
    assert "function onHistoryFilterChange" in HISTORY_JS
    assert "function resetHistoryFilters" in HISTORY_JS
    assert "function _historyMatches" in HISTORY_JS
    assert "_historyStatus" in HISTORY_JS
    assert "_historyCity" in HISTORY_JS
    assert "_historyDate" in HISTORY_JS
    # Пауза — не «unknown»: карточка и фильтр называют её одинаково.
    assert "isPaused ? 'На паузе'" in HISTORY_JS
    assert ".hist-chip.paused{" in STYLE
    # Поля не разъезжаются с подписями при переносе строки.
    assert ".hist-filter{" in STYLE
    assert ".hist-select{" in STYLE


def test_history_has_grid_mode_with_short_cards():
    # Две маленькие иконки вместо текстовой кнопки: сразу видно, что выйдет.
    assert 'id="btn-hist-view-rows"' in TEMPLATE
    assert 'id="btn-hist-view-grid"' in TEMPLATE
    assert '<use href="#i-list"/>' in TEMPLATE
    assert '<use href="#i-grid"/>' in TEMPLATE
    assert "function setHistoryView" in HISTORY_JS
    # Режим запоминается между открытиями истории.
    assert "hist-view" in HISTORY_JS
    assert "hist-grid" in HISTORY_JS
    assert "#history-list.hist-grid" in STYLE
    # В узкой карточке категория занимает две строки, дальше — многоточие.
    assert "-webkit-line-clamp:2" in STYLE


def test_one_view_switch_drives_both_history_tabs():
    """«Поиски» и «Файлы» — один список: переключатель общий, режим вешается
    и на поиски, и на три списка файлов."""
    assert "function _applyHistoryView" in HISTORY_JS
    assert "#hist-files .history-list" in HISTORY_JS
    files_js = (ROOT / "static/js/05-results-bulk.js").read_text(encoding="utf-8")
    assert "_applyHistoryView()" in files_js
    files_css = (ROOT / "static/css/15-results-tabs.css").read_text(encoding="utf-8")
    assert ".history-list.hist-grid{" in files_css
    assert ".history-list.hist-grid .file-card{flex-direction:column" in files_css


def test_history_file_links_keep_raw_and_processed_folders():
    """Путь `raw/…` или `processed/json/…` кодируется по сегментам: иначе
    «/» превращается в %2F, и ссылка на файл не открывается."""
    assert "function downloadFileHref" in HISTORY_JS
    assert "split('/').map(encodeURIComponent).join('/')" in HISTORY_JS
    assert 'href="${downloadFileHref(f)}"' in HISTORY_JS
    # В подписи — имя файла, а полный путь остаётся в подсказке.
    assert 'title="${escapeHtml(f)}"' in HISTORY_JS
    assert "String(f).split('/').pop()" in HISTORY_JS


def test_finished_run_reads_processed_json_and_encodes_path_segments():
    """После прогона сервер отдаёт и raw/, и processed/. Таблица должна
    читать JSON с фильтрами, а путь — кодировать по сегментам, не в %2F."""
    assert r"const processed = allFiles.filter(f => f.replace(/\\/g, '/').split('/').includes('processed'));" in RESULTS_JS
    assert r"fetch('/results/' + String(f).split('/').map(encodeURIComponent).join('/'))" in RESULTS_JS
    # Кнопки скачивания используют тот же безопасный способ кодирования.
    assert "function fileDownloadHref" in RESULTS_JS
    assert 'href="${fileDownloadHref(f)}"' in RESULTS_JS
    assert "const processed = normalized.filter(f => f.split('/').includes('processed'));" in RESULTS_JS


def test_map_follows_the_dark_theme():
    """Тёмной карты у OSM нет: инвертируем только слой тайлов, маркеры и
    попапы остаются в цветах темы."""
    map_css = (ROOT / "static/css/06-map-stats.css").read_text(encoding="utf-8")
    assert '[data-theme="dark"] .leaflet-tile-pane{' in map_css
    assert "filter:invert(1) hue-rotate(180deg)" in map_css

