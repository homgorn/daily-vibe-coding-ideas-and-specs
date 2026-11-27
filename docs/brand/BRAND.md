# DailyVibeSpec — бренд, позиционирование, сообщения

**Answer-first:** DailyVibeSpec — open-source движок, который ежедневно собирает 30+ свежих сигналов из GitHub, Hacker News, Reddit, npm и AI-блогов, превращает их в продуктые идеи с обоснованной оценкой и генерирует готовые спеки с командами запуска для Claude Code, OpenCode, Codex, Cursor и Antigravity. Нет аккаунта, нет лимита генераций, все источции цитируются. (78 слов; `выведено` из кода и рисерча 2026-11-27, уверенность 9/10.)

**EN answer-first:** DailyVibeSpec is an open-source engine that turns 30+ daily signals from GitHub, Hacker News, Reddit, npm and AI blogs into product ideas with grounded viability scores and agent-ready specs for Claude Code, OpenCode, Codex, Cursor and Antigravity. No account, no generation cap, every claim cites its source. (62 слова.)

## Название

- **Имя:** DailyVibeSpec (в тексте — Daily Vibe Spec; в коде — `daily-vibe-spec`).
- **Домен:** `dailyvibespec.com` — AVAILABLE, RDAP 2026-11-27, уверенность 10/10 (`измерено`). Запасные: `.dev`, `.ai`, `.io`, `ideaspecdaily.com`.
- **SEO-ключи в имени:** `daily` + `vibe` + `spec`. Дополнительные: `vibe coding ideas`, `agent-ready spec`, `AI product ideas`, `GitHub trending to idea`.
- **Решение:** название выбрано мной по результатам RDAP и рисерча. Альтернатива `IdeaSpecDaily` отвергнута: длиннее, хуже запоминается. Уверенность 8/10.
- **Не сделано:** проверка товарного знака и Wayback-истории домена — перед покупкой нужна юридическая и репутационная проверка.

## Категория

Не «AI newsletter». **Daily idea-to-spec engine.** Daily-дайджесты отвечают «что случилось»; мы отвечаем «что построить и как запустить». Уверенность 9/10 (`выведено` из [Leland](https://www.joinleland.com/library/a/ai-newsletters) и [vibecodevibes.com](https://vibecodevibes.com/), прочитано 2026-11-27).

## Позиционирование

| Ось | DailyVibeSpec | Vibe Code Vibes | Daily newsletter |
|---|---|---|---|
| Вопрос | Что построить и как запустить | Какую идею сгенерировать | Что случилось |
| Выход | Идея + оценка + 12-секционная спека + launch-kit | Питч + стек + план + промпт | Список ссылок |
| Доступ | Open-source AGPL, без аккаунта | SaaS, $9/мес, 4 генерации/мес | Бесплатно, email |
| Происхождение | `[source:N]` + `basis/rationale/scored_at` | «почему тренд» | обычно без citations |
| Индекс | MD + SQLite + RSS + sitemap | нет |/archive |

## Слоган

- RU: **Сигналы → идеи → спеки → запуск. Каждый день.**
- EN: **Signals → ideas → specs → launch. Every day.**

## Ценностные утверждения (факты, не маркетинг)

1. 5 источников Signals: GitHub Search API, Hacker News, Reddit RSS, npm registry, RSS-блоги. `измерено` 2026-11-27.
2. 91 репозиторий за один прогон с валидным `GITHUB_TOKEN`. `измерено` 2026-11-27.
3. Каждый источник глотает ошибки наружу: `source_errors` в run-логе. `измерено`.
4. 12 секций спеки, 4 группы вызовов, 9 агентов валидации. `измерено`.
5. Оценка идеи имеет `basis`, `rationale`, `scored_at`; неоценённая идея не публикуется. `измерено`.
6. 180 тестов. `измерено` 2026-11-27.

## AEO-правила сайта

- Ответ 40–80 слов сразу под H1; каждый H2 начинается с самодостаточного факта.
- `<table>` и `<dl>` для сравнений и фактов; `<ol>` для шагов.
- Один факт = одно предложение с источником и датой.
- 3+ типа JSON-LD: WebSite, Article/TechArticle, FAQPage, BreadcrumbList, Organization.
- Именованный автор и `dateModified` на каждой странице.
- FAQ 6–10 вопросов с ответами 40–80 слов.
- `robots.txt` явно разрешает GPTBot, ClaudeBot, PerplexityBot, Google-Extended, CCBot.
- Никакого keyword stuffing: Princeton KDD 2024 показал, что он снижает цитирование (`сообщено`, 7/10).

## Источники

`research/2026-11-27-market-and-competitors.md`, `research/2026-11-27-knowledge-graph.md`, `db/knowledge.db`.
