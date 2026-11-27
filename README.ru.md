# DailyVibeSpec

**DailyVibeSpec — open-source движок, который ежедневно собирает 30+ свежих сигналов из GitHub, Hacker News, Reddit, npm и AI-блогов, превращает их в продуктовые идеи с обоснованной оценкой и генерирует готовые спеки с командами запуска для Claude Code, OpenCode, Codex, Cursor и Antigravity. Нет аккаунта, нет лимита генераций, каждый факт со ссылкой на источник.** (48 слов)

[English version](README.md) · [Исходный код](https://github.com/homgorn/daily-vibe-coding-ideas-and-specs) · [Сайт](https://homgorn.github.io/daily-vibe-coding-ideas-and-specs) · [Исследования](research/INDEX.md) · [Решения](docs/10-decisions/)

## Факты

| Факт | Значение | Как проверено |
|---|---|---|
| Источников | 5: GitHub Search API, Hacker News, Reddit RSS, npm registry, RSS AI-блогов | запуск `fetch_all()`, 2026-11-27 |
| Репозиториев за прогон | 91 с валидным `GITHUB_TOKEN` (8–14 без токена) | прямой запрос к API, 2026-11-27 |
| Оценка идеи | market / competition / time_to_mvp / risk + итог, поля `basis`, `rationale`, `scored_at` | `src/engine/synthesize/__init__.py` |
| Секций спеки | 12, Генерируются в 4 сгруппированных вызовах | `SPEC_GROUPS`, ADR-007 |
| Агентов валидации | 9, каждый должен пройти до публикации | `src/engine/validate/__init__.py` |
| Тесты | 180 проходят, сеть заблокирована на уровне socket | `python -m pytest tests/ -q` |
| Лицензии | Код AGPL-3.0 · Контент CC BY-NC-ND 4.0 | `LICENSE`, constitution.md §2 |

## Что делает

Восемь фаз одной командой:

```
fetch → news → ingest → synthesize → spec → validate → index → site + dashboard
```

1. **Fetch** — поиск репозиториев GitHub, Hacker News, Reddit RSS, реестр npm и AI-блоги. Каждый источник пишет собственные ошибки в лог прогона; мёртвый источник не выглядит как пустой.
2. **News** — LLM анализирует заголовки RSS. Новости без продуктовой возможности помечаются просмотренными с записанной причиной; при падении вызова остаются в очереди.
3. **Ingest** — ручные идеи из `ingest/inbox.md`, `candidates/` и `manual/`.
4. **Synthesize** — кластеризация по смыслу, не по источнику; каждый кластер даёт 1–3 продуктовые идеи с письменным обоснованием оценки.
5. **Spec** — спека Spec Kit + BMAD на 12 секций с командами запуска для пяти IDE. Несгенерированная спека помечается и блокируется, а не заполняется шаблоном.
6. **Validate** — девять агентов проверяют данные, цитаты, frontmatter, картинки, видео, лимиты постов, SEO/GEO, ссылки и юридические проверки. Идея без оценки пройти не может.
7. **Index** — многоуровневые MD-индексы (глобальный → день → кластер → тег → идея), RSS и sitemap.
8. **Site + dashboard** — статический HTML, JSON-LD, FAQ, answer-first-страницы и JSON-дашборд, пересобираемый из закоммиченной SQLite.

## Быстрый старт

```bash
python -m pip install -r requirements.txt

# Офлайн-прогон: без сети и ключей
cp .env.example .env
python src/cli.py status
python -m pytest tests/ -q

# Живой прогон (нужен OPENROUTER_API_KEY; GITHUB_TOKEN поднимает число записей)
python src/cli.py run

# Пересборка выходов без LLM
python src/cli.py build-index
python src/cli.py dashboard
python src/cli.py build-site
```

`models.provider: mock` в `config.yaml` включает заглушку — весь пайплайн работает офлайн. Тесты делают именно так и дополнительно блокируют исходящие сокеты.

## DailyVibeSpec и конкуренты

| Вопрос | DailyVibeSpec | Vibe Code Vibes | AI-дайджест |
|---|---|---|---|
| Что построить и как запустить | Идея + оценка + спека на 12 секций | Питч + стек + план + промпт | Что случилось сегодня |
| Доступ | Open-source AGPL, без аккаунта, свой сервер | SaaS, $9/мес, 4 генерации бесплатно | Бесплатная рассылка |
| Доказательства | URL источников + обоснование оценки | Объяснение тренда | Обычно нет |
| Публикация | Markdown, SQLite, RSS, сайт, JSON | Веб-дашборд | Архив писем |

Цифры конкурентов — [Vibe Code Vibes](https://vibecodevibes.com/) и [Leland](https://www.joinleland.com/library/a/ai-newsletters), прочитано 2026-11-27. Это `сообщено`, а не моё измерение.

## Почему оценка не выдумана

Ранние версии ставили `50/100` на каждую идею без всякой оценки. Это нарушало конституцию проекта: число выглядело как результат анализа, которого не было. Сейчас оценка несёт `basis`, `rationale` и `scored_at`; если модель не вернула оценку, идея сохраняется с `basis: none` и валидатор блокирует публикацию. См. [ADR-010](docs/10-decisions/ADR-010-llm-synthesis-and-grounded-viability.md).

## Оптимизация под нейропоиск

Сайт построен по Answer-First: самодостаточный ответ на 40–80 слов сразу под заголовком, таблицы фактов, восемь FAQ, именованный автор, `dateModified`, три типа JSON-LD на страницу (на главной — WebSite, Organization, FAQPage; в статьях — Article, BreadcrumbList, FAQPage) и явные `Allow` для GPTBot, ClaudeBot, PerplexityBot, Google-Extended и других краулеров. Обоснование — [GEO (Aggarwal et al., KDD 2024)](https://arxiv.org/abs/2311.09735) и [наш рисерч](research/2026-11-27-market-and-competitors.md).

## Частые вопросы

<details><summary>Нужен ли API-ключ?</summary>Нет. При <code>models.provider: mock</code> весь пайплайн работает офлайн. Для живого синтеза нужен ключ OpenRouter, для 30+ записей в день — токен GitHub.</details>

<details><summary>Откуда идеи?</summary>Из пяти источников: GitHub Search API, Hacker News, Reddit RSS, реестр npm и RSS AI-блогов. Блог-фиды ограничены окном 14 дней и 20 записями на фид, чтобы архивы не топили свежие сигналы.</details>

<details><summary>Что если LLM недоступна?</summary>Кластеризация переключается на группировку по источнику, идеи сохраняются без оценки и не публикуются — вместо выдуманного числа. Неудачная пачка новостей остаётся в очереди на следующий прогон.</details>

<details><summary>Могут ли тесты испортить репозиторий?</summary>Нет. Сессионная фикстура перенаправляет все выходные каталоги во временную папку; <code>tests/test_isolation.py</code> проверяет, что после полного прогона <code>index/</code> и <code>publish/</code> нетронуты. См. ADR-011.</details>

## Статус

Фаза 1 [дорожной карты](ROADMAP.md): пайплайн работает и обкатывается ежедневно. Publish Ledger, валидация и статический сайт работают. Медиа-бандлы, боты, email-ингест, PWA и платные оферты запланированы на последующие фазы и **пока не реализованы**.

## Документы

- [Конституция](constitution.md) · [Spec](spec.md) · [Plan](plan.md) · [Tasks](tasks.md) · [Roadmap](ROADMAP.md)
- [ADR](docs/10-decisions/) · [Бренд](docs/brand/BRAND.md) · [Ревью 2026-10-03](docs/reviews/2026-10-03-engine-review.md)
- [Индекс рисерчей](research/INDEX.md) · [Граф знаний](research/2026-11-27-knowledge-graph.md) · [Legal checklist](docs/legal/)

## Лицензии

Код: [AGPL-3.0](LICENSE). Контент и артефакты: [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Сторонние источники указываются ссылкой и не копируются дословно.
