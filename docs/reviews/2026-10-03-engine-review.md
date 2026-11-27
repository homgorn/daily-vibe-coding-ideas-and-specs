# Ревью движка — 2026-10-03

**Объём:** все MD верхнего уровня, `docs/`, ADR-001..009, 137 тестов, `src/cli.py`, `src/engine/*` (23 модуля), `config.yaml`, workflow, состояние `db/engine.db` (602 items / 11 ideas / 11 specs / 4 clusters).
**Метод:** чтение кода + сверка документов с кодом + замеры по БД и git.
**Тесты:** `python -m pytest tests/ -q` → **137 passed** за 35 с.
**Дашборд опубликованного сайта:** `build-site` → 26 страниц, 0 битых ссылок, 1 отсечён legal-агентом.

---

## 0. Что реально работает (честно)

Это не «скелет», а работающий пайплайн с продуманными решениями:

- **Спеки перестали быть пустыми.** ADR-006/007/008/009 — цепочка настоящей инженерной работы: извлечение JSON из вендернутого ответа, дробление на 4 группы по 12 секций, `FALLBACK_MARKER` вместо тихого фолбэка, восстановимость частичной спеки, запрет кэшировать структурно-битые ответы. Это ровно тот класс инцидентов, где проект обычно и ломается, — здесь он пойман и закрыт.
- **Провайдерский слой честный.** Ретраи только на 429/5xx; `URLError` рвёт цепочку сразу; бюджет по стадиям; `cache=False` — забота реестра, а не параметр запроса. `tests/conftest.py` блокирует сеть на сессию — тесты не могут случайно уйти в реальный LLM.
- **Гейт публикации на границе.** `_filter_validated()` в `site.py:213` — правильное место для проверки: рендер здесь и есть публикация.
- **Отсутствие утечек путей.** `_rel_path` / `_rel_link` / `_sanitize_public_json` — три слоя защиты, `test_site` проверяет собранный HTML.
- **ADR-качество высокое.** Контекст с замерами, Alternatives Considered таблицей, Negative consequences, Known Imprecision. ADR-009 — образец.

**Вывод:** инфраструктура (engine, валидация, публикация, LLM-экономика) сделана грамотно. Проблемы — не в том, *как* построено, а в том, **что не построено вовсе**.

---

## 1. BLOCKER

### B1. Тесты пишут в живой `index/` — и фикстуры уже в публичном репозитории

`tests/test_index.py:24` изолирует БД (`init_db(tmp_path/...)`), но `engine.index.INDEX_DIR` — константа на `ROOT`, и `build_all_indexes(conn)` пишет в **настоящий** `index/`. Изоляция БД без изоляции выходного каталога.

Проверено: **все 9 файлов `index/`, отслеживаемые в HEAD, содержат тестовые фикстуры.**

```
index/INDEX.md                   POLLUTED
index/clusters/cluster_1.md      POLLUTED
index/days/2026-09-28.md         POLLUTED
index/ideas/idea_1.md            POLLUTED   → "AI Code Review Bot", 68/100
index/ideas/idea_2.md            POLLUTED   → "MCP Server Manager", 68/100
index/tags/tag_*.md (×3)         POLLUTED
```

То есть коммит `f83fc3a` («chore: generated artifacts … md indexes») закоммитил вывод тестов как глобальный индекс проекта. Публичный индекс сайта — фикстуры.

Побочно: `index/days/2026-09-28.md` удалён, `index/days/2026-10-03.md` создан — то есть запуск `pytest` **удалил** страницу реального дня и заменил её сегодняшней тестовой.

Тот же класс бага, что уже признан в CHANGELOG для `db/engine.db` («написал две фиктивные идеи в реальный engine.db») — там починили один тест, но не устранили причину: выходные каталоги прошиты `ROOT` на уровне модуля и не патчатся в этом тесте.

**Доказательство воспроизводится:** `pytest tests/test_index.py -q` → `git status --short index` показывает `M index/INDEX.md`, `D index/days/2026-09-28.md`, `?? index/days/2026-10-03.md`.

### B2. `synthesize` не синтезирует — LLM не вызывается вообще

`src/engine/synthesize/__init__.py`:

- `cluster_items()` (стр. 53) — группировка **только по источнику**. Никакой кластеризации по смыслу.
- `synthesize_ideas()` (стр. 72) — идея = **первый item кластера**. `title = first["title"]`, `summary = first["description"][:300]`.
- `viability` (стр. 89) — литерал `{market:50, competition:50, time_to_mvp:50, risk:50, score:50, confidence:50}`.

`complete` и `get_provider` импортированы (стр. 15) и **не используются**.

Проверено по БД: 4 кластера (`Github`, `Hn`, `Ingest`, `News`) → 11 идей, у всех `score=50 confidence=50`. Идеи 10–18 — это заголовки конкретных GitHub-репозиториев и статей, а не продукты.

Это ядро продукта: `spec.md` §4 «Synthesize: кластеризация, синтез идей, Viability Score (market/competition/time-to-MVP/risk, 0–100, confidence), тренды рынка» и §Успех «≥5 идей/день». `tasks.md` 1.6 помечено `[x]` «кластеры, дедуп, идеи, Viability Score (LLM + fallback)». `AGENTS.md`: «LLM clustering (with source-based fallback)». В коде нет ни ветки LLM, ни фолбэка — только фолбэк.

**Уверенность 10/10** (проверено чтением + замером БД).

### B3. `GITHUB_TOKEN` не читается нигде

`fetch_all(config, token=None)` (`fetch/__init__.py:171`) вызывается из `cmd_run` как `fetch_all(cfg)` (`cli.py:137`) — токен всегда `None`. `secret()` в `config.py:40` используется только для `OPENROUTER_API_KEY` (`providers/__init__.py:143`).

**Следствие:** GitHub Search идёт анонимно с лимитом 60 req/час. Отсюда 8–14 items/прогон вместо 30+.

`TODO.md` и `AGENTS.md` формулируют блокер как «нужен валидный `GITHUB_TOKEN`». Это неверная диагностика: токен не поможет, пока нет обвязки. Он у тебя есть в `.env` и игнорируется.

**Второй дефект в том же месте.** Первый запрос (`fetch/__init__.py:116`):

```python
f"stars:>100 created:>{since} sort:stars"
```

`sort:stars` — невалидный квалификатор внутри `q=` (сортировка задаётся параметром `&sort=`). Ошибка глотается `except Exception: continue` (стр. 126) — основной запрос «свежие фичи» молча не работает.

### B4. `item_tags` пуста — теги не связаны ни с одним item

`tags` = 4 строки (`github`, `hn`, `ingest`, `news`), `item_tags` = **0 строк**.

`synthesize.save_ideas()` (стр. 148) делает `INSERT OR IGNORE INTO tags` и на этом останавливается — связи с `item_tags` не создаёт. Результат по всему стеку:

- `spec.load_idea()` (стр. 71) читает теги через `item_tags` → всегда пусто.
- Все 11 спек: `tags: []` в frontmatter, `- **Tags**:` пустая строка в теле.
- `index/tags/` содержит только теги, которые в БД есть как строки без привязки; счётчики = 0.
- `site._meta_line()` (стр. 148) не выводит теги → SEO/GEO keywords (`jsonld["keywords"]`) не заполняются.

То есть уровень индекса «тег» из `constitution.md` §3 формально существует, а данных в нём нет.

---

## 2. SIGNIFICANT

### S1. `news`: 180 новостей помечены обработанными без единого анализа

`analyze_news()` (`news/__init__.py:138`) — это `SELECT ... WHERE processed = 0`. Никакого анализа. `run_news()` (стр. 170) сразу вызывает `mark_news_processed(conn, ...)` на всё, что выбрал.

Итог по БД: `processed=1 → 180`, `processed=0 → 43`. Новости извлекаются, сохраняются и навсегда помечаются обработанными, ни разу не будучи прочитанными. `tasks.md` 1.4 `[x]` «news: RSS news feeds → **analyze** → идеи», `spec.md` §2.

### S2. Publish Ledger пуст — обязательное требование не выполняется

`publish_ledger` = **0 строк**, при этом:
- `plan.md` §3: «ни один пост без записи»;
- `spec.md` §Успех: «100% публикаций с валидацией и **записью в реестр**»;
- `cli.py:63,69` и `cmd_dashboard` считают и показывают эту таблицу как метрику.

Модуля `publish/ledger.py` нет — `publish/__init__.py` = 302 байта (заглушка). Сейчас 10 спек опубликованы на GitHub Pages, ноль записей в реестре. Формально 0% от «100%».

### S3. `content_bundles` = 0 — «полный бандл на идею» не производится

README: «Every idea → full launch package: spec, prompts, marketing kit, investor kit, ads, visuals, video, course lesson». В коде `media/` — 228 байт (заглушка), `src/engine/courses/` — пустой каталог, `content_bundles` пуст.

### S4. Дашборд на GitHub Pages вечно пустой

`dashboard/data.json` в `.gitignore` (строка «Dashboard runtime»), `pages.yml` делает чистый `actions/checkout` → файла нет. `build_site` (`site.py:543`) копирует `index.html` при его наличии и **пропускает** `data.json` при отсутствии. Локально `data.json` есть — поэтому баг невидим при разработке и гарантирован на проде.

`dashboard/index.html` делает `fetch("data.json").then(r => r.json())` → 404 → пустой экран.

### S5. `run` не обновляет дашборд, но публикует его

Восемь фаз `cmd_run` не включают генерацию `data.json` — она только в отдельной команде `dashboard`. Но `build_site` копирует этот файл в `site/`. Публикуемый дашборд всегда отстаёт на произвольное число прогонов.

### S6. `canonical` во frontmatter спеки указывает на несуществующий URL

`store.write_spec` (`store/__init__.py:132`): `canonical: {_base_url()}/specs/{idea_id}` → `.../specs/10`. Сайт генерирует `specs/spec-10-f-droid-2-0.html`. Два разных каноникала: в MD мёртвый, в HTML (`site.py:91`) живой. Для Фазы 2 (WordPress) это битая ссылка в `<link rel="canonical">`.

### S7. Рассинхрон статуса идеи между БД и артефактом

`synthesize.save_ideas` (стр. 132) при дубле по `source_url` возвращает существующий `id` и делает `continue`. Но `write_idea_artifacts` (стр. 154) всё равно перезаписывает артефакт с `"status": "new"`. Наблюдаемо в `data/2026-09-28/specs/10_f-droid-2-0.md`: frontmatter `status: draft`, тело `- **Status**: new`, при этом в БД `status = spec`.

### S8. Промпт спеки учит модель писать литеральный `\n`

`spec/__init__.py:248`:

```python
requested = {key: f"## {heading}\\n\\n..." for key, heading in SPEC_SECTIONS if key in outstanding}
```

`\\n` в исходнике → литеральные `\n` в примере формы → `json.dumps` показывает модели `"## Problem\\n\\n..."` → модель копирует это как **текст**. Результат в `data/2026-09-28/specs/10_f-droid-2-0.md:26`:

```
## Problem\n\nF-Droid's current client faces challenges in delivering...
```

В Markdown это не заголовок, а абзац с escape-последовательностью. В опубликованной версии то же самое (`publish/en/specs/10_f-droid-2-0.md`) — и `site.py` отрендерил это как `<h2>` с прилипшим текстом. Один из 11 артефактов публикуется битым; остальные 10 — потому, что модель в этот раз послушалась.

Плюс та же переменная `requested` несёт две ответственности: список ключей для промпта **и** пример формы.

### S9. Фаза валидации в пайплайне проверяет только спеки

`cmd_run` фаза 6 (`cli.py:195`) итерирует `PUBLISH_DIR/"en"/"specs"`. Идеи не валидируются никогда в пайплайне — единственный гейт для них живёт в `site.py`. Спеки при этом попадают в `publish/` **до** валидации.

### S10. KPI считается двумя разными способами

- `cmd_run` (`cli.py:269`): `total_fetched` — только **новые** за этот прогон.
- `cmd_status` (`cli.py:82`) и `build_site` (`site.py:480`): `mentions WHERE day = today` — за день.

Второй прогон в тот же день покажет `WARNING: 8 < 30`, хотя за день 40. Пайплайн печатает ложную тревогу; `status` показывает «✓».

### S11. `fetch_all` игнорирует `config.yaml`

Реализованы только `fetch_github` и `fetch_hacker_news`. Не читаются: `github_search_topics` (топики захардкожены, `fetch/__init__.py:89`), `reddit_rss`, `npm_weekly`, `rss_blogs`, `producthunt`. Функций `fetch_reddit`/`fetch_npm`/`fetch_rss_blogs` нет.

### S12. `docs/legal/` пуст — конституция требует чек-лист как гейт

`constitution.md` §5: «Legal-чек-лист обновляется еженедельно; **без его прохождения — никаких публикаций**». `AGENTS.md`: «`docs/legal/` — compliance checklist, must pass before public publishing». Каталог существует и пуст. Гейта не существует.

### S13. `docs/` потерян — 12 документов из `tasks.md` 0.4

В дереве только `docs/10-decisions/` (11 файлов) и пустой `docs/legal/`. Нет: architecture, data-model, pipeline, publishing, media-video, courses, runbook, glossary, user-guide, kpi, legal — 11 из 12.

README §Docs обещает: «`docs/` — architecture, data model, pipeline, publishing, runbook, glossary, user guide (RU), KPI, legal checklist». Все эти ссылки ведут в пустоту.

### S14. Уровень индекса «категория» никогда не строится

`constitution.md` §3: «всё индексируется (глобальный → день → **категория** → кластер → тег → идея)». `ensure_index_dirs()` создаёт `index/categories/`, `build_all_indexes` в него не пишет (0 обращений к `categories` во всём коде). Каталог пуст.

### S15. Три писателя артефактов ни разу не вызываются

`write_raw_items`, `write_ranking`, `write_course_lesson` — по 1 вхождению (само определение). `data/*/raw`, `publish/en/rankings`, `publish/en/courses` пусты во всех днях. `AGENTS.md` описывает их в списке «Key implementation details — verified» как работающие.

### S16. Пайплайн простаивает 6 дней; 2 прогона из 17 упали

Последний прогон — 2026-09-27 15:17 (`run_logs` id 17). Сегодня 2026-10-03. Данные за 4 дня (09-24…09-27) при требуемых 14. `status` в ROADMAP: «Фаза 1 [~] В РАБОТЕ», критерий выхода — 14 дней без падений. Динамика mentions: 142 → 241 → 122 → **95**, т.е. падает.

### S17. Опубликованные страницы идей почти пустые — 11 из 11 в эфире

`synthesize_ideas` (стр. 95): `content=f"## Idea from {cluster.name}\n\n{summary}"`. Дальше — `write_idea` пишет frontmatter + этот текст целиком.

Полный `publish/en/ideas/10_F-Droid-2-0.md` (224 байта):

```markdown
---
idea_id: 10
title: "F-Droid 2.0"
summary: "F-Droid 2.0"
origin: research
status: new
viability_score: 50
viability_confidence: 50
tags: ["hn"]
related: []
date: 2026-09-25
---

## Idea from Hn

F-Droid 2.0
```

Заголовок источника, повторённый дважды, под заголовком кластера. Это тело «идеи». Размеры всех 11 файлов: **224–850 байт**, то есть 2–4 строки содержания. Они опубликованы на GitHub Pages прямо сейчас, проходят валидацию (frontmatter полный) и попадают в RSS, sitemap, JSON-LD.

Это видимая сторона B2: не «идеи бедные», а страницы идей не содержат ничего, кроме исходного заголовка.

Побочно из того же файла видно расхождение тегов: у идеи `tags: ["hn"]` (из `cluster.name.lower()`), у спеки idea 10 — `tags: []` (из `spec.load_idea()`, читающего `item_tags`). Один и тот же тег в одном стеке представлен двумя разными источниками истины. Это и есть B4 в действии.

### S18. `date` во frontmatter = дата перезаписи, а не дата идеи

`write_idea` (`store/__init__.py:169`) пишет `date: {today}` — дату запуска. `save_ideas` при дубле по `source_url` (стр. 132) не обновляет `ideas.created_at` в БД, но артефакт перезаписывается. Idea 10: `created_at` в БД — 2026-09-27, `date` во frontmatter — 2026-09-25, спека — 2026-09-28. Три разных даты на одну идею.

`site._rss()` берёт `pubDate` из этого `date`, `site._sitemap()` — `lastmod` из него же. Лента RSS и sitemap публикуют дату перезаписи.

### S19. `git status` падает — репозиторий в деградированном состоянии

```
fatal: gitfile does not point to a valid repository: frameworks/bmad-method/.git
```

`frameworks/bmad-method` — сломанный gitlink (тот же субмодуль уже «удалялся и пересоздавался» — коммиты `f524b8b`, `5619f71`). Любая команда `git`, обходящая субмодули, возвращает exit 1.

### S20. Незакоммиченная работа: правка движка и CI-workflow не в git

На момент ревью в рабочем дереве два незакоммиченных артефакта:

```
 M src/engine/publish/site.py      (mtime 2026-09-28 07:23, HEAD — 21:08 того же дня)
?? .github/workflows/ci.yml
```

`site.py` содержит добавленную `_dedupe_entries()` (дедуп страниц по `idea_id`) — то есть последний коммит `1fe7a18` («Give the Pages workflow its own concurrency group») прошёл **не с этим кодом**. Совпадает с TODO.md: «Коммит `src/cli.py` + всех новых файлов в git (после восстановления не закоммичено)».

`ci.yml` никогда не коммитился — значит **тесты в CI не запускались ни разу**. При этом `AGENTS.md` требует «Run tests before committing — CI will fail», а `pages.yml` (единственный workflow в git) тесты не гоняет вообще: он делает `checkout → pip → build-site → deploy`. То есть сломанную инфраструктуру публикации CI не проверял.

Обратите внимание на `ci.yml:20`: `python -m pytest tests/ -q` в CI означает, что тесты запишут фикстуры в `index/` и `publish/en/INDEX.md` прямо в рабочую копию CI. Само по себе сборку не сломает (`build-site` читает `publish/en/specs` и `publish/en/ideas`, а не `index/`), но грязное дерево в CI — признак B1, который workflow унаследует.

---

## 3. MINOR

| # | Файл:строка | Проблема |
|---|---|---|
| m1 | `validate/__init__.py:55` | `warnings` и `score` вычисляются и **никогда не влияют на гейт** — `all_passed` смотрит только на `passed`, а он равен `len(errors)==0`. Спека с 10 предупреждениями зелёная. Инфраструктура качества мертва: 9 агентов, реально провалить могут только `text` и `seo_geo` (оба — по отсутствию frontmatter), остальные неспособны выдать `error`. |
| m2 | `fetch/__init__.py:126`, `news/__init__.py:82`, `store/__init__.py:70` | `except Exception: continue` / `pass` без детализации. Битый источник неотличим от пустого — именно так и остался незамеченным сломанный GitHub-запрос (B3). |
| m3 | `providers/__init__.py:185` | `_set_cache` пишет `response.content[:2000]` в колонку `prompt`. Промпт в кэше обрезан — теряется диагностическая ценность, ради которой `tools/audit_cache_keys.py` и существуют. |
| m4 | `providers/__init__.py:171` | `_get_cached` не сверяет `model`: ответ, полученный другой моделью, вернётся как попадание в кэш по тому же ключу. |
| m5 | `providers/__init__.py:276` | `get_provider()` кэширует `_registry` глобально и игнорирует `config` при повторных вызовах. Первый вызов в процессе фиксирует конфигурацию навсегда — источник «зелёного прогона, который ничего не доказывает». |
| m6 | `spec/__init__.py:408` | `from engine.providers import get_provider` внутри цикла по идеям (модуль уже импортирован в строке 15). |
| m7 | `validate/__init__.py:241` | `if len(content) > 280 and "twitter" in content.lower()` — лимит Twitter проверяется по вхождению слова «twitter» в тексте, а не по типу артефакта. |
| m8 | `validate/__init__.py:345` | `investment\|investor\|pitch\|funding` ищется по всему тексту → ложные срабатывания. ADR-009 §Known Imprecision сам фиксирует: спека про Waymo отсечена за слово «investors» в перечне аудитории. |
| m9 | `validate/__init__.py:202` | Внешние изображения принимаются без проверки (`pass`); отсутствие `og:image` — warning, то есть не влияет на гейт. |
| m10 | `providers/__init__.py:73` | `max_tokens` по умолчанию 4096 при `models.max_tokens: 2000` в конфиге — два источника правды для одного значения. |
| m11 | `index/__init__.py:22` | `ensure_index_dirs` создаёт `categories`, которая не используется (S14). |

---

## 4. Дрейф документации

| Утверждение | Реальность |
|---|---|
| `tasks.md` 0.4 «docs/ (12 документов + шаблон + 5 ADR)» `[x]` | Есть только `10-decisions/`; 11 из 12 документов отсутствуют |
| `tasks.md` 1.1 / `AGENTS.md` «fetch: GitHub + HN + RSS + npm + Reddit» `[x]` | Реализованы 2 из 5 фетчеров |
| `tasks.md` 1.6 «Viability Score (LLM + fallback)» `[x]` | LLM нет вообще, значение — литерал 50 |
| `tasks.md` 1.4 «news → analyze → идеи» `[x]` | Анализа нет, новости помечаются обработанными непрочитанными |
| `tasks.md` 1.10 / `constitution.md` §3 «5 валидационных агентов» | В коде 9 (CHANGELOG это отметил и вынес владельцу; ADR так и нет) |
| `README.md` §Status «Phase 0 — bootstrap» | Фаза 1, 17 прогонов, 137 тестов |
| `README.md` «Publish — Publish Ledger (single source of truth)» | Таблица пуста, модуля нет |
| `README.md` «Media — visual bundles: cards, carousels, OG, video» | `media/` = 228 байт, `content_bundles` = 0 |
| `plan.md` §Стек «Сайты: Astro (SSG)» | Свой генератор `site.py` на Python-Markdown |
| `plan.md` «vendored submodules spec-kit, BMAD-METHOD» | `frameworks/bmad-method` — битый gitlink (S19) |
| `ROADMAP.md` «Реализовано: ADR-001…ADR-005» | Есть ADR-006…009 |
| `AGENTS.md` «Store: write_raw_items …» в «verified» | Функция ни разу не вызвана (S15) |
| `AGENTS.md`/constitution §3 «индекс: global → day → **категория** → cluster → tag → idea» | Уровень `categories` не строится (S14) |
| `TODO.md` Фаза 1 «Осталось» | Не содержит ни `GITHUB_TOKEN`-обвязки, ни synthesize-LLM, ни news-анализа, ни publish_ledger, ни dashboard-фазы |
| `TODO.md` Фаза 0 `[ ] Git-репо на GitHub (public) + push` | Репозиторий существует (`homgorn/daily-vibe-coding-ideas-and-specs`) |
| Счётчики тестов: 67 / 72 / 74 / 76 / 79 / 87 в CHANGELOG; 67 в `tasks.md` и `ROADMAP`; 79 в `AGENTS.md` | Фактически **137** |

---

## 5. Порядок работ (предлагаемый)

**Немедленно (блокеры данных/репозитория):**
1. Изолировать `INDEX_DIR`/`PUBLISH_DIR` в `tests/test_index.py` (и во всех тестах, пишущих в файлы) → пересобрать `index/` и закоммитить чистый.
2. Починить `_fetch` wiring: `fetch_all(cfg, token=secret("GITHUB_TOKEN"))` + исправить GitHub `q=` (`&sort=stars`).
3. Связать теги: `save_ideas` → `INSERT OR IGNORE INTO item_tags`.

**Блокирует ценность продукта:**
4. Реализовать LLM-синтез: кластеризация + idea synthesis + viability (иначе `spec.md` §4 и §Успех не закрываются никогда).
5. `news.analyze` — либо реальный анализ, либо перестать помечать `processed`.

**Публикация и учёт:**
6. `publish/ledger.py` + запись на каждый канал (S2).
7. Раскоммитить `dashboard/data.json` из `.gitignore` либо генерировать в CI из `engine.db` (S4).
8. `canonical` в `write_spec` → реальный slug (S6).

**Гигиена и документация:**
9. `write_spec` example-shape без `\\n` (S8).
10. Починить `frameworks/bmad-method` gitlink (S19).
11. Закоммитить `site.py` и `ci.yml` (S20) — иначе каждый следующий коммит снова несёт чужой diff.
12. Написать `docs/legal/checklist.md` (S12) + ADR на 5 vs 9 агентов.
13. Синхронизировать README/AGENTS/TODO/ROADMAP/tasks с кодом (раздел 4) — отдельным ADR, чтобы дрейф не вернулся.

---

## 6. Уверенность

| Утверждение | Уверенность |
|---|---|
| B1 — тесты пишут в живой `index/`, фикстуры в HEAD | 10/10 (проверено `git show HEAD:index/…` по всем 9 файлам) |
| B2 — `synthesize` без LLM, viability=50 | 10/10 (чтение кода + `SELECT viability FROM ideas`) |
| B3 — `GITHUB_TOKEN` не читается | 10/10 (единственное чтение `secret()` — `OPENROUTER_API_KEY`) |
| B4 — `item_tags` пуста | 10/10 (`SELECT COUNT(*)` = 0) |
| S1 — новости помечены без анализа | 10/10 (код + 180 строк `processed=1`) |
| S4 — дашборд пуст на проде | 9/10 (логика `.gitignore` + workflow однозначны; не проверял живой сайт) |
| S17 — страницы идей почти пустые | 10/10 (прочитан полный `publish/en/ideas/10_F-Droid-2-0.md`, 224 байта) |
| m1 — warnings не влияют на гейт | 9/10 (код однозначен; не перебрал все 9 агентов на способность выдать `error`) |
| Точный порядок исправлений в §5 | 6/10 (зависит от твоих целей по приоритету) |

---

## 7. Вопросы к владельцу

1. **Что важнее — трафик/объём (fetch ≥30/день) или глубина (настоящий синтез идей)?** Сейчас не сделано ни то, ни другое; чинить оба сразу — вдвое дороже.
2. **Phase 1 exit criteria (14 дней) — дожимаем или пересматриваем?** 6 дней простоя, динамика падает.
3. **Constitution §3: 5 или 9 агентов?** CHANGELOG вынес это владельцу 2026-09-27, ответа нет. Нужен ADR.
4. **`docs/` — восстанавливать 11 документов или переписать README под фактический (код + ADR + этот review)?** Восстановление по памяти даст выдумку (нарушение §1).
5. **`docs/legal/checklist.md`** — писать сам, на основе конституции §5 + GDPR/EU AI Act/FTC?