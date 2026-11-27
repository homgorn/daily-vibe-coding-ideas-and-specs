# ROADMAP

Стратегические фазы проекта. Операционные пункты — в TODO.md. Еженедельно сверять и двигать статусы.

## Фаза 0 — Бутстрап [x] ЗАВЕРШЕНА
**Цель:** репа живёт, документы есть, движок запускается локально.
**Статус:** завершена 2026-09-24.
**Результат:** 67 тестов, все модули Phase 1 реализованы, полный CLI, SDD-структура (5 ADR).

## Фаза 1 — Обкатка пайплайна (14 дней) [~] В РАБОТЕ
**Цель:** движок стабильно выдаёт ≥30 фич/день, ≥5 идей/день, ≥3 спеки/неделю; индексы строятся; валидация не пропускает мусор.
**Правила:** каждый день — ручной ревью дайджеста (10 мин); фидбек (рейтинги 1–5) в БД; пустой день — тоже отчёт.
**Осталось:**
- [x] Реальный LLM-провайдер (OpenRouter free tier, живые вызовы 2026-09-27)
- [x] GITHUB_TOKEN + живой fetch (91 item, 2026-11-27)
- [x] News-модуль с LLM-анализом (2026-11-27)
- [ ] Живой прогон после сброса free-квоты 2026-11-28T00:00Z
- [ ] 14 дней стабильных прогонов (сейчас 4 дня данных)
**Выход из фазы:** 14 дней без падений, KPI-таблица заполнена, первая неделя публикаций в GitHub Pages.

## Фаза 2 — Публикации, боты, контент-киты [ ]
**Цель:** Publish Ledger + WP + GH Pages + CF Pages + TG owner-бот + email-ингест + media-бандлы + первый курс.
**Каналы текста:** WP (EN), GitHub Pages, CF Pages (поддомен), Telegram, LinkedIn, Bluesky, VK.
**PWA + пуши:** manifest + Service Worker + offline-кэш; Web Push (VAPID).
**Авторы:** бренд-редакция + персоны (решение в этой фазе).
**Монетизация-прототип:** оферты Launch Kits (Lite/Standard/Premium) — структура, без приёма денег.

## Фаза 3 — Видео [ ]
**Цель:** YouTube + TikTok (полу-авто), видео-бандл на каждую идею, форматы 9:16/16:9/1:1, TTS, субтитры, AI-disclosure.
**Позже:** IG/FB и прочие видео-площадки.

## Фаза 4 — Реклама и полная автоматизация [ ]
**Цель:** Meta Ads (MCP-адаптер), креативы на идею, affiliate-мост, авто-постинг, полный автопайплайн.
**Управление через TG:** /run-daily, /status, /approve — control-plane.

## Фаза 5 — Масштаб и перманент [ ]
**Цель:** IPFS/Arweave-зеркала, уникальные домены, API для B2B, marketplace спеков, community, Mentor-агент, ML-прогноз трендов.

## Языковая стратегия
- **EN** — публикации: GitHub, WP, X, Substack, YouTube, LinkedIn, Bluesky
- **RU** — ты (логи, отчёты) + каналы: Telegram, VK, Дзен
- **Позже:** ES, PT (видео с локализацией TTS/субтитров), затем другие

## Модель обновления
- **Weekly (пн):** обновление frameworks (spec-kit, BMAD-METHOD submodules) + диф + constitution; legal-чек-лист; KPI-сводка
- **По событию:** новый ингест/новость → инкрементальный прогон

## SDD-структура (Spec-Driven Development)
- `constitution.md` — нерушимые правила
- `spec.md` — what/why
- `plan.md` — how (технический план)
- `tasks.md` — разбивка на задачи с статусами
- `docs/10-decisions/ADR-{NNN}-{slug}.md` — Architecture Decision Records
- `docs/10-decisions/_TEMPLATE.md` — ADR-шаблон
- Реализовано: ADR-001…ADR-012 (SQLite+MD, Spec Kit+BMAD, validation, multi-level index, LLM provider, fail-loud spec generation, grouping, recovery, retry, LLM synthesis, test isolation, 9 agents)
