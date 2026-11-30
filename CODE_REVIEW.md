# 📋 Code Review: SomaFM TUI Player

**Дата проверки:** 4 октября 2026 г.
**Версия:** 0.9.0 (HEAD `dc9a8e4`)
**Метод:** полный прогон тестов, статический анализ ruff 0.16, динамическое воспроизведение дефектов (pty/объекты/mock-сервер), ручной аудит 19 файлов / 5 645 LOC
**Статус:** ✅ все 4 критических и 9 required исправлены; 517 тестов проходят

---

## ✅ Что проверено

| Проверка | Результат |
|----------|-----------|
| Тесты | **517 passed, 0 skipped, ~1.1 s** (после исправлений) |
| Исходники | 19 файлов, 5 645 строк; тесты — 6 372 строки |
| ruff 0.16 (в venv, в зависимостях проекта отсутствует) | 342 замечания в `somafm_tui/`: 19 `F821`, 4 `F401`, 181 `FA100` |
| `F821` | 19 — только ложные (строковые D-Bus-сигнатуры в `mpris_service.py`); реальных undefined-name нет |
| `Mock()` без `spec=` | 173 (плюс 40 использований `spec=`) |
| Python | 3.12.13 в venv; заявлена поддержка 3.8 |

Дефекты ниже воспроизведены, а не выведены только из чтения кода: C1, C2, C3, C4, R4, R6, R9 и двойной retry — запуском; R1/R2/R3/R5/R7/R8 — трассировкой конкретных строк.

---

## ✅ Статус после исправлений

Исправлены все пункты `C1-C4` и `R1-R9`, включая обнаруженный при проверке MPRIS дефект
инициализации (`CanControl` был объявлен writable без setter — интерфейс не создавался на dbus-next 0.2.3).

Что подтверждено регресс-тестами:

- `player` импортируется без `mpv`, `requests` и `dbus_next`; `--list-themes` работает до проверки зависимостей;
- SIGTERM/SIGINT останавливают `state.is_running()`; истёкший sleep timer возвращает `True` и сбрасывается;
- help-оверлей помещается в 24 строки, скроллится, `j/k` в поиске вводятся как текст;
- favorites используют выбранный канал из отфильтрованного списка, а не индекс общего списка;
- HTTP 500 даёт ровно 3 попытки, а не 12; битый/не-list кэш favorites не ломает запуск;
- `--config` создаёт файлы рядом с пользовательским конфигом;
- MPRIS `Next/Pause/Volume/Metadata/Quit` работают через `player.playback`/`player.state`.

Оценки ниже описывают исходную ревизию и оставлены для истории.

## 📊 Общая оценка

| Категория | Оценка | Комментарий |
|-----------|--------|-------------|
| **Архитектура** | ⭐⭐⭐⭐☆ | Чистое ядро `core/`, DI и callbacks; минус за 1 061-строчный `ui.py` и связность импортов, породившую C1/C4 |
| **Тесты** | ⭐⭐⭐⭐☆ | 496 тестов и хорошие fixtures, но `player.py`/`main()` не покрыты, 173 `Mock()` без `spec=`, 3 теста заскипаны из-за известного бага |
| **Корректность** | ⭐☆☆☆☆ | 3 `NameError`-пути, мёртвые сигналы, неработающий sleep timer и help на стандартном терминале |
| **Безопасность** | ⭐⭐⭐☆☆ | Валидация конфига отличная; предсказуемый `/tmp/.somafmtmp` и логи 0644 |
| **CI/CD** | ⭐⭐☆☆☆ | Релизы настроены, но quality-gates непринудительные, линтеров нет, `py_compile` не проверяет `core/` |
| **Документация** | ⭐⭐⭐⭐☆ | README/CHANGELOG/CONTRIBUTING подробные, но описывают неработающие `--volume`, `--play` и «опциональный» D-Bus |

---

## 🔴 Critical (проверено запуском)

### C1. `NameError` в `player.py`: импорты внутри `main()` не видны методам класса

`player.py:648-660` импортирует `MPRISService`, `run_mpris_loop`, `fetch_channels`, `load_channel_usage`,
`clean_channel_usage`, `sort_channels_by_usage` **локально внутри `main()`**. Методы `SomaFMPlayer`
ищут их в module scope — там их нет.

Воспроизведено три пути:

```
# dbus_allowed = true
player.py:312  NameError: name 'MPRISService' is not defined

# channels=None
Error fetching channel list: name 'fetch_channels' is not defined  → sys.exit(1)

# SomaFMPlayer() без config
player.py:238  NameError: name 'validate_config' is not defined
```

Дополнительно: `_fetch_channels_sync` (`player.py:338-364`) ловит `NameError` как `Exception`, печатает
сообщение и делает `sys.exit(1)` — библиотечный конструктор завершает процесс вместо исключения.

Тесты не ловят: `tests/test_player.py:74-76` прямо фиксирует, что тесты `SomaFMPlayer` и `main()`
не пишутся. ruff `F821` показывает 14 реальных undefined-name в `player.py` — это ровно C1.

**Fix:** перенести нужные импорты на уровень модуля (или в отдельный lazy-контейнер),
а в `_fetch_channels_sync` бросать `ConnectionError`, не делая `sys.exit` из класса. ~15 строк.

### C2. Сигналы не останавливают приложение

Хендлер (`player.py:194-204`) пишет `player.running = False` и `player._signal_received = True`,
а главный цикл (`player.py:566`) проверяет `state.is_running()` → `state.running` /
`state._signal_received` (`state.py:443-449`). Это разные объекты — запись уходит в никуда.

Проверено на объектах: после `handler(SIGTERM)` у player `running=False`, но
`state.is_running()` остаётся `True`. В pty из предыдущей ревизии SIGINT/SIGTERM также не завершали процесс.
Выход возможен только через `q`. То же мёртвое присваивание — MPRIS `Quit` (`mpris_service.py:34-35`).

Тест `test_signal_handler_sets_flags` проверяет только запись флагов, но не то, что цикл их читает.
`state.set_signal_received()` (`state.py:451-453`) вообще никем не вызывается — это подтверждает,
что сигнальный путь остался подключён только к `player`, а не к `state`.

**Fix:** в хендлере вызывать `player.state.stop()` и `player.state.set_signal_received()`
(`state.py:439-453`), затем регресс-тест «после хендлера `state.is_running() is False`».

### C3. Sleep timer не срабатывает (логическая инверсия)

`state.check_sleep_timer()` (`state.py:310-327`) проверяет остаток только внутри
`if self.sleep_timer.is_active():`. Но `is_active()` (`timer.py:29-31`) возвращает
`end_time > time.time()`; в момент истечения и после него это **False**, поэтому ветка
`remaining <= 0` недостижима.

Воспроизведено:

```
end_time = now - 1s   → is_active()=False, check_sleep_timer()=False   # таймер истёк, приложение живёт
end_time = now + 0.5s → remaining=0,      check_sleep_timer()=True    # окно < 1 c
```

Главный цикл вызывает проверку раз в 10 секунд (`player.py:569-573`), поэтому шанс попасть
в субсекундное окно до истечения — около 10%. На практике таймер «срабатывает» редко.
Отображение таймера тоже гаснет после истечения, оставляя старое значение на экране.

Тест `test_check_sleep_timer_expired` (`tests/test_state.py:608-618`) создаёт несуществующий
атрибут `_remaining_seconds` и заканчивается `assert result is True or remaining <= 0` —
проходит по второй части даже когда `result is False`. Это ложное покрытие.

**Fix:** проверять `self.sleep_timer.end_time is not None and self.sleep_timer.end_time <= time.time()`;
`_last_timer_check` в `check_sleep_timer` не нужен. Тест — с реальным `end_time` в прошлом и проверкой
`result is True`, плюс интеграционный тест выхода из цикла.

### C4. `check_dependencies()` недостижим, а «опциональный» D-Bus обязателен

`player.py:104-108` импортирует `curses`, `mpv`, `requests` на уровне модуля, `111-116` —
`config`/`themes`/`models`/`ui`/`core`, а `core/__init__.py:9` → `core/playback.py:12` →
`mpris_service.py:12-15` → `dbus_next`. `check_dependencies()` вызывается только в `main()`
(`player.py:641-644`), то есть **после** этих импортов. Комментарий `104-105` («safe to import…
because check_dependencies() is defined above») неверен: определение функции не откладывает импорт.

Воспроизведено:

```
sys.modules['mpv'] = None       → import somafm_tui.player → ModuleNotFoundError (до main)
заблокирован dbus_next         → import somafm_tui.player → ModuleNotFoundError (до main)
```

Последствия: дружелюбные инструкции `check_dependencies` не показываются никогда; на macOS
`dbus-next` исключён маркером `platform_system=='Linux'`, и приложение не стартует, хотя README
называет D-Bus опциональным; даже `--list-channels` требует `mpv`/`dbus-next`, потому что импорт
модуля происходит раньше разбора аргументов.

**Fix:** импортировать `mpv`/`curses`/`requests`/`dbus_next` после `check_dependencies()` (внутри
`main` или фабрики), `mpris_service` подключать лениво в `_init_mpris` и только под `TYPE_CHECKING`
для аннотаций. Добавить smoke-тест импорта/старта с заблокированными опциональными модулями.

---

## 🟠 Required

### R1. MPRIS-методы обращаются к несуществующему API

`mpris_service.py:78-137` использует `self.player._play_channel`, `current_index`, `is_playing`,
`is_paused`, `_toggle_playback` — у `SomaFMPlayer` этих атрибутов нет (они в `PlaybackController`
и `StateManager`). `Pause` падает на первом же `self.player.is_playing`; `Next`/`Previous` — на
`current_index`. Дополнительно `update_metadata` (`mpris_service.py:212-246`) читает
`self.player.current_channel`, которого тоже нет, а `Quit` (`34-35`) пишет `player.running`.

После фикса C1 подсистема всё равно мертва. `Volume` (`159-166`) возвращает жёстко `1.0` и не
синхронизируется с mpv; `CanSeek=True` (`199-200`) при no-op `Seek`.

Тесты не ловят: `player = Mock()` автосоздаёт любые атрибуты, а интерфейсы `MediaPlayer2*`
не тестируются вовсе (`tests/test_mpris_service.py` проверяет только init/start/stop).

**Fix:** передавать в MPRIS `playback`/`state` (или фасад), маршрутизировать методы в
`play_channel`/`next_channel`/`toggle_playback`, синхронизировать `Volume`; тесты — `Mock(spec=...)`.

### R2. `--volume` и config-volume не применяются на старте

`player.py:264` создаёт `mpv.MPV(...)` без `volume`; значение из CLI пишется в config
(`player.py:688-689`), но `PlaybackController.set_volume()` (`playback.py:219-226`) вызывается
только при нажатии v/b. До первого нажатия mpv играет на своём дефолте (100), хотя футер
показывает значение из config через `get_volume()` (`playback.py:231-233`).

**Fix:** после создания mpv вызывать `playback.set_volume(config['volume'])` или передать
`volume=` в `mpv.MPV`; тест на стартовое значение.

### R3. `--play` не играет, `--config` игнорируется, `--verbose` не читается

`player.py:747-761` находит канал, печатает `Playing: X`, но ничего не запускает
(комментарий «Will be played when UI starts» не реализован). `--config` — `pass`
(`player.py:692-694`), хотя `--help` обещает альтернативный файл. `--verbose` объявлен
(`cli.py:127-131`), но нигде не читается: логирование всегда DEBUG.
Бонус: `--theme` применяется после `validate_config` (`player.py:686-687`) и обходит whitelist тем;
`apply_theme` молча откатывается на default, но в config/state остаётся невалидное имя.

**Fix:** реализовать `--play` через `state.current_index` + `playback.play_channel` до `run()`,
либо убрать флаги из `--help`; валидировать тему; `--verbose` → уровень логирования.

### R4. Баг индекса в favorites-only режиме

`playback.py:269-283`: `toggle_channel_favorite` берёт `state.current_index` (индекс в
**отфильтрованном** списке) и индексирует им **полный** `player_instance.channels`.
Воспроизведено: при favorites=`['b']`, выбранном `b` и `current_index=0` лайкается `a`
(favorites становится `['a','b']`).

**Fix:** брать `self.state_manager.get_selected_channel().id` или искать id в полном списке;
регресс-тест с включённым `show_only_favorites`.

### R5. Сравнение объекта с id в кэше отрисовки

`ui.py:267-271`: `current_channel != self._prev_current_channel_id` сравнивает `Channel` со
строкой `id` (кэш пишется строкой в `ui.py:317`) → всегда `True` во время игры →
playback-панель полностью очищается и перерисовывается 20 раз/сек, частичный кэш обесмыслен.

**Fix:** `current_channel.id if current_channel else None` в сравнении.

### R6. Help-оверлей не виден на стандартном терминале (24-30 строк)

`ui.py:972-1060`: `help_text` содержит 32 строки, `box_height = len(help_text) + 2 = 34`
(`1013`), `box_y = (max_y - 34) // 2` (`1015`). При 24/30/33 строках `box_y` отрицательный;
первый `stdscr.move(box_y, ...)` (`1021`) бросает `curses.error`, который молча проглатывается
(`1060-1061`) — экран не меняется. При 34+ строках рисуется 201 `addstr`.

Проверено на fake-window: 24/30/33 строки → 0 вызовов `addstr`; 34/40 → 201.
`HELP_OVERLAY_HEIGHT=32` (`constants.py:150`) не используется, пейджинга нет.

**Fix:** клипать `box_height` по `max_y - 2`, рисовать только помещающиеся строки и/или
добавить прокрутку; тест с окном 80x24.

### R7. Метаданные mpv уже сейчас пишут в curses из чужого потока

python-mpv запускает `_loop` в `MPVEventHandlerThread` (`mpv.py:911`), и property-observer
вызывается в этом потоке. Обработчик `player.py:397-427` из observer вызывает
`playback.update_metadata()` (мутирует историю/метаданные) и `_display_interface()`
(`player.py:421`) — то есть curses-вызовы и состояние UI из фонового потока, параллельно
с главным циклом. Это не «после фикса MPRIS», а текущий баг; curses не потокобезопасен,
возможны гонки истории/метаданных и редкие падения.

**Fix:** observer должен только складывать событие в `queue.Queue`/флаг; применять метаданные
и перерисовывать в главном цикле. Для MPRIS — тот же паттерн после R1.

### R8. `j`/`k`/`l` в поиске — мёртвые ветки; 3 теста заскипаны

`input.py:94` обрабатывает любой printable-символ раньше, чем `j`/`k`/`l` (`96-99`, `108-118`),
поэтому эти клавиши всегда добавляются в запрос и никогда не навигируют/не играют.
Тесты `tests/test_input.py:225-231`, `242-248`, `284-290` прямо помечены
`pytest.skip('Source code bug: ...')`. Зелёный прогон скрывает известный дефект.

**Fix:** решить UX: либо в поиске печатаются все буквы (тогда удалить мёртвые ветки и
переписать тесты на стрелки/Enter), либо навигация по `Ctrl+J/K/L`; заскипанные тесты
либо чинить, либо удалить вместе с ветками.

### R9. Старт без сети может занять ~2 минуты

`fetch_channels` (`channels.py:32-58`) при устаревшем кэше сначала идёт в сеть и только
после ошибки читает stale cache. При этом retry применяется дважды: urllib3
`Retry(total=3)` (`http_client.py:104-109`) и ручной цикл `range(self.retries)`
(`169-192`). На mock-сервере с HTTP 500 измерено **12 запросов** (3 × 4), а не 9, как
указано в предыдущей ревизии. При `timeout=10` и недоступном хосте это до ~120 с + backoff
до появления хоть какого-то сообщения (curses ещё не запущен).

**Fix:** оставить один слой retry (например, urllib3), проверять stale cache сразу/параллельно,
уменьшить timeout для стартового запроса и показывать прогресс; тест на количество попыток.

---

## 🟡 Consider

- **Security (локальный):** предсказуемый `/tmp/.somafmtmp` (`player.py:127`) под кэш и логи.
  Любой локальный пользователь может заранее создать каталог/файл, подложить `channels.json`
  с произвольными stream-URL (mpv их проиграет) и читать логи (0644). → `mkdtemp`/`XDG_RUNTIME_DIR`
  с правами `0700`, отдельный файл лога.
- **Favorites-файл читается на каждый кадр:** `ui.display` вызывает `state.get_channel_favorites`
  и `get_channels_to_display` (`state.py:117-120`), а `update_scroll_offset` (`146-152`) —
  ещё раз. При 20 FPS это 1-2 JSON-чтения/кадр (≈28 µs каждое, замерено). → кэшировать `Set`
  в `StateManager` и инвалидировать при toggle. Заодно `load_favorites` (`channels.py:200-209`)
  ловит только `JSONDecodeError`: `null`/число дадут `TypeError`, `PermissionError` не ловится
  и может уронить отрисовку. → `(OSError, TypeError, ValueError)`.
- **Пустой favorites-режим:** при `show_only_favorites=True` и пустом файле
  `get_channels_to_display` возвращает **все** каналы (`state.py:117-120`), хотя UI пишет
  «Only favorites». Решить: пустой экран с подсказкой или честный fallback.
- **MPRIS-свойства:** `Volume` всегда `1.0`, `CanSeek=True` при no-op `Seek`, `Position=0`.
  После R1 синхронизировать с mpv/состоянием.
- **Дублирование:** `TEMP_DIR`/`CACHE_DIR` (`player.py` vs `constants.py`), `ARTWORKS_TIMEOUT`,
  `API_URL` vs `SOMAFM_API_URL`, `HTTP_*`; `INSTRUCTION_ITEMS` (`constants.py:153`) расходится
  с реальным футером (`ui.py:706`); `themes.py` держит module-level состояние (терпимо, но
  требует сброса в тестах).
- **Мёртвый код:** `terminal.py` (+390 строк `test_terminal.py`), `AppConfig` и
  `TrackHistoryEntry` (+тесты) не используются продакшн-кодом; `get_volume_icon`;
  `update_channel_usage`, `get_valid_channel_ids`, `is_track_favorite`; `reset_theme_cache`;
  `_fetch_channels_async` (`player.py:366-395`) не только недостижим, но и сломан: обнуляет
  `self.channels` и определяет callback, ни разу не вызывая `fetch_channels_async`.
  `INSTRUCTION_ITEMS`, `HELP_OVERLAY_HEIGHT`, `CHANNEL_PANEL_MIN/MAX_WIDTH` не используются
  (`ui.py` берёт литералы 25/40). Локальные импорты в `main()` `save_config`, `get_color_themes`,
  `init_custom_colors`, `apply_theme`, `fetch_channels_async`, `save_channel_usage`,
  `MPRISService`, `run_mpris_loop` не нужны.
- **`ui.py` — 1 061 строка** и смешивает иконки, рендеринг панелей, кэш, оверлеи и notifications.
  Разбить на `ui/panels.py`, `ui/overlays.py`, `ui/icons.py` (или хотя бы иконки/константы).
- **Тесты:** 173 `Mock()` без `spec=`; `test_stop_with_bus` (`test_mpris_service.py:110-133`)
  не вызывает `service.stop()` и ничего не проверяет; `test_check_sleep_timer_expired` проходит
  вакуумно; тесты `terminal`/`models` поддерживают мёртвый код. `player.py`/`main()` — 0 тестов.
- **CI:** `python -m py_compile somafm_tui/*.py` не проверяет `somafm_tui/core/`;
  coverage-gate с `continue-on-error: true`; Codecov грузит `coverage.xml`, который не
  генерируется (`--cov-report=term-missing` только в консоль); ruff/mypy не настроены и не
  запускаются, хотя ruff ловит C1 (14 × F821).
- **Узкие терминалы:** volume-индикатор требует ≥26 колонок, sleep-overlay — ≥30; при меньшей
  ширине `curses.error` глушится и элемент просто не появляется. Help — см. R6.
- **`--theme` обходит whitelist** (R3) и может сохраниться в config при следующем `z/x`;
  `validate_config` вернёт default только на следующем старте.

---

## ✅ Сильные стороны

1. **Архитектура ядра.** `core/{state,playback,input}` + `ui` + `models` + сервисы, DI через
   конструкторы, callbacks для изменений. `player.py` — оркестратор, а не бог-объект.
2. **Валидация конфига.** `config.validate_config` — строгие типы, диапазоны, whitelist тем,
   обрезка строк, безопасные дефолты; `set_allowed_themes()` против произвольных имён.
3. **HTTP-клиент.** Пул соединений, timeout, backoff, thread-safe singleton и `shutdown_http()`
   на выходе. Минус — двойной retry (R9).
4. **Автономные CLI-команды.** `--list-channels`, `--search`, `--favorites`, `--list-themes`
   работают без curses/mpv (при установленных зависимостях).
5. **Тесты.** 496 тестов, хорошие fixtures, глубокая логика `state`/`playback`/`input`/`channels`;
   минусы — см. C3, R8 и Consider.
6. **Документация.** README/CHANGELOG/CONTRIBUTING/VERSIONING подробные, полный CI-конвейер
   PyPI + AUR + Sigstore; минус — расхождения с фактическим поведением.
7. **`constants.py`.** Лимиты и magic numbers вынесены; минус — часть констант не используется
   или дублируется в других модулях.

---

## 🔧 Приоритеты

### Priority 0 — блокеры (≈40 строк)

1. Импорты `player.py` → module scope/lazy; `_fetch_channels_sync` без `sys.exit` (C1, C4).
2. Хендлер сигналов → `state.stop()` + `set_signal_received()` (C2).
3. `check_sleep_timer` → проверка `end_time <= now`; честный тест (C3).

### Priority 1 — неработающий функционал

4. MPRIS → `playback`/`state`, `Volume`/`Quit`, spec-моки (R1).
5. Volume при старте mpv (R2).
6. `--play`/`--config`/`--verbose`: реализовать или убрать (R3).
7. Toggle favorite по `get_selected_channel().id` (R4).
8. `playback_changed` сравнивать `.id` (R5).
9. Help-оверлей: клип/пейджинг (R6).
10. Метаданные mpv — в очередь главного потока (R7).
11. Поиск: убрать мёртвые ветки или Ctrl-навигацию, разскипать тесты (R8).
12. Один слой retry + stale cache без ожидания сети (R9).

### Priority 2 — инфраструктура качества

13. `/tmp` → `mkdtemp`/`XDG_RUNTIME_DIR` 0700.
14. CI: убрать `continue-on-error`, генерировать `coverage.xml`, добавить `ruff` + `mypy`,
    проверять `core/` в `py_compile`, smoke-тест `SomaFMPlayer`/`main()` с моками.
15. Тесты: `spec=`/`autospec`, убрать вакуумные assert, удалить тесты мёртвого кода.
16. Чистка мёртвого кода/дублей констант; разбить `ui.py`.

---

## 📈 Метрики

| Метрика | Значение |
|---------|----------|
| Файлов Python (исходники) | 19 |
| Строк кода (без тестов) | 5 645 |
| Строк тестов | 6 372 |
| Самый большой модуль | `ui.py` — 1 061 строка |
| Тесты | **496 passed, 3 skipped** (1.98 s) |
| `Mock()` без `spec=` / с `spec=` | 173 / 40 |
| ruff (source) | 374: 33 F821 (19 ложных), 24 F401, 170 FA100 |
| Замечаний в ревью | 4 critical, 9 required, 11 consider |

---

## 🗺 Карта проблем по файлам

```
somafm_tui/
├── player.py           🔴 C1 (импорты), 🔴 C2 (сигналы), 🔴 C4 (deps), 🟠 R2, R3, R7, R9
├── mpris_service.py    🔴 C1 (импорт), 🟠 R1 (не тот API), C2 (Quit), 🟡 Volume/CanSeek
├── core/state.py       🔴 C3 (sleep timer), 🟡 favorites I/O, пустой fallback
├── ui.py               🟠 R5 (Channel vs id), 🟠 R6 (help 34 строки), 🟡 1 061 LOC
├── core/playback.py    🟠 R4 (индекс favorites), R2 (volume-init)
├── core/input.py       🟠 R8 (мёртвые j/k/l)
├── http_client.py      🟠 R9 (12 запросов), 🟡 кастомный retry
├── channels.py         🟡 favorites loader, stale-cache порядок
├── config.py           ✅ хорошо (кроме обхода темы)
├── constants.py        🟡 дубли/неиспользуемые константы
├── terminal.py         🟡 мёртвый модуль (+тесты)
├── models.py           🟡 AppConfig/TrackHistoryEntry не используются
└── cli.py              ✅ хорошо; 🟡 --config/--verbose не реализованы
```

---

## 📎 Команды проверки

```fish
.venv/bin/python -m pytest -q
.venv/bin/ruff check somafm_tui --statistics
.venv/bin/python -m pytest --cov=somafm_tui --cov-report=term-missing  # нужен pytest-cov

# Ручные smoke-проверки (должны завершаться по INT/TERM):
script -qec '.venv/bin/somafm-tui' /dev/null   # затем kill -INT <python pid>
```

---

## 📝 Заключение

После рефакторинга v0.9.0 у проекта действительно хорошая архитектура ядра и быстрый
тестовый набор. Но перенос импортов в `main()` сломал три стартовых пути (C1) и сделал
`check_dependencies()` бесполезным (C4); сигналы (C2) и sleep timer (C3) не работают;
MPRIS мертва, а help не открывается на стандартном 80x24. Тесты зелёные, потому что
самые рискованные модули пропущены, часть моков без `spec=`, а один тест таймера проходит
вакуумно. Два дополнительных дефекта (R6, R7) найдены при этой проверке и в предыдущей
ревизии отсутствовали.

**Общая оценка: 6.0/10** — Priority 0 (≈40 строк) и Priority 1 поднимают до 8.5/10;
инфраструктура качества и чистка мёртвого кода — до 9/10.

---

*Отчёт обновлён 04.10.2026 (предыдущая ревизия — 6.5/10 по версии 0.9.0; исходная — v0.6.5 от 19.03.2026).*
