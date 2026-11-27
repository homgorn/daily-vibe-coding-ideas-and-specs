# Граф знаний — 2026-11-27

**Назначение:** машиночитаемая память проекта. MD — для человека, SQLite — для поиска и вывода. Каждый триплет несёт `evidence_kind` (`measured` / `reported` / `derived`), URL и дату. Confidence 0–10.

## Онтология

| Тип | Описание | Примеры |
|---|---|---|
| `Product` | Продукт или сервис | DailyVibeSpec, Vibe Code Vibes, The Rundown AI |
| `Organization` | Команда/издатель | Princeton University, OpenRouter, GitHub |
| `Source` | Источник сигнала | GitHub Search API, HN topstories, RSS blogs |
| `Artifact` | Артефакт движка | idea, spec, index, site, ledger |
| `Concept` | Понятие | GEO, AEO, viability, answer-first, grounding |
| `Paper` | Публикация | GEO: Generative Engine Optimization (KDD 2024) |
| `Decision` | Решение проекта | ADR-010, ADR-011, ADR-012 |
| `Metric` | Измерение | 91 item/прогон, 180 тестов, $9/мес |
| `Domain` | Домен | dailyvibespec.com |

## Предикаты

`competes_with`, `uses_source`, `produces`, `differs_from`, `derived_from`, `cites`, `measures`, `enables`, `blocks_until`, `gates`, `confirms`, `registers`, `available_as`.

## Триплеты (посев)

| Субъект | Предикат | Объект | Уверенность | Evidence |
|---|---|---|---|---|
| DailyVibeSpec | competes_with | Vibe Code Vibes | 9 | derived, research/2026-11-27-market-and-competitors.md |
| DailyVibeSpec | differs_from | AI newsletter | 9 | derived, Leland 2026-11-27 |
| DailyVibeSpec | uses_source | GitHub Search API | 10 | measured, tools/probe + fetch_all |
| DailyVibeSpec | uses_source | Hacker News | 10 | measured |
| DailyVibeSpec | uses_source | Reddit RSS | 9 | measured (429 на 3 из 4) |
| DailyVibeSpec | uses_source | npm registry search | 10 | measured, 81 items/run |
| DailyVibeSpec | uses_source | RSS blogs | 10 | measured (после окна даты) |
| DailyVibeSpec | produces | idea with grounded viability | 10 | measured, tests/test_synthesis.py |
| DailyVibeSpec | produces | agent-ready spec | 9 | measured, 11 specs in repo |
| DailyVibeSpec | produces | publish_ledger row | 10 | measured, tests/test_ledger.py |
| Vibe Code Vibes | measures | 149 ideas, 11 categories | 10 | reported, https://vibecodevibes.com/ |
| Vibe Code Vibes | measures | 7 live sources | 10 | reported, https://vibecodevibes.com/resources/github-trending |
| Vibe Code Vibes | measures | 4 free generations/month, Pro $9 | 10 | reported, https://vibecodevibes.com/pricing через главную |
| The Rundown AI | measures | 1.7M subscribers | 8 | reported, doomers.ai, 2026-11-27 |
| TLDR AI | measures | 1.15M subscribers | 9 | reported, doomers.ai, 2026-11-27 |
| GEO paper | enables | up to 40% citation lift | 10 | reported, arXiv:2311.09735, KDD 2024 |
| GEO paper | blocks_until | keyword stuffing | 9 | reported, GeoCopy/aithinkerlab |
| Answer-first | enables | citation in first 30% of page | 8 | reported, Zyppy 2025 through aithinkerlab |
| Answer-first | measures | 40-60 word direct answer | 9 | reported, Yozigo/Harbor SEO |
| dailyvibespec.com | available_as | domain | 10 | measured, RDAP 2026-11-27 |
| ideaspecdaily.com | available_as | domain | 10 | measured, RDAP 2026-11-27 |
| vibespec.com | blocks_until | registered | 10 | measured, RDAP 2026-11-27 |
| ADR-010 | gates | unscored idea publication | 10 | measured, validate.check_viability |
| ADR-011 | gates | test writes to tracked index/ | 10 | measured, tests/test_isolation.py |
| ADR-012 | confirms | 9 validation agents | 10 | measured, validate_artifact |
| OpenRouter free tier | blocks_until | 1000 requests/day quota reset | 10 | measured, HTTP 429 X-RateLimit-Reset=2026-11-28T00:00Z |
| nvidia/nemotron-3-super-120b-a12b:free | blocks_until | HTTP 404 model retired | 10 | measured, 2026-11-27 |
| liquid/lfm-3-1.7b:free | available_as | cheap tier model | 10 | measured, GET /api/v1/models |

## Хранение

`db/knowledge.db` (создаётся `tools/knowledge_graph.py seed`). Таблицы:

- `entities(id, kind, name UNIQUE, note, confidence)`
- `triples(id, subject, predicate, object, confidence, evidence_kind, source_url, observed_at)`
- `evidence(id, claim, kind, source_url, observed_at, confidence)`

## Запросы

```bash
python tools/knowledge_graph.py seed
python tools/knowledge_graph.py query DailyVibeSpec
python tools/knowledge_graph.py query --predicate competes_with
python tools/knowledge_graph.py stats
```

## Правила

- `reported` — только с URL + датой. `measured` — только с моим прямым запросом. `derived` — минимум из двух的证据.
- Новая информация добавляется, не перезаписывает старую: `observed_at` хранит историю.
- Удаление — только с двойного подтверждения владельца.
