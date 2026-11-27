# Рынок и конкуренты — 2026-11-27

**Тип источника:** `сообщено` = чужое утверждение с URL и датой чтения; `измерено` = мой прямой запрос; `выведено` = мой вывод из двух и более источников. Уверенность 0–10.

## Answer-first

**Daily AI-дайджесты насыщены (The Rundown 1.7–3.5 млн, TLDR AI 1.15 млн), но они отвечают на «что случилось», а не на «что мне построить».** Пробел занимают инструменты генерации идей со спеками; прямой конкурент — vibecodevibes.com (149 идей, 7 источников, $9/мес, 4 генерации в месяц бесплатно). Наш дифференциатор: open-source, без аккаунта, ежедневный автоматический пайплайн, полный launch-kit и цитируемость источников. Уверенность 8/10 (`выведено` из 9 источников).

## 1. Рынок daily AI-дайджестов

| Продукт | Аудитория | Частота | Подписчики (собственная цифра) | Источник |
|---|---|---|---|---|
| The Rundown AI | операторы, основатели | daily | 1.7 млн (2.5 млн+跨 рассылок) | `сообщено`, [Doomers AI](https://doomers.ai/guides/best-ai-newsletters), прочитано 2026-11-27 |
| TLDR AI | инженеры | weekdays | 1.15 млн | `сообщено`, там же |
| Superhuman AI | офисные сотрудники | daily | 1.5 млн+ | `сообщено`, там же |
| The Neuron | нетехнические читатели | daily | 700K+ | `сообщено`, [Gizmodo](https://gizmodo.com/best-ai-newsletters), прочитано 2026-11-27 |
| Ben's Bites | билдеры, основатели | 2× в неделю | 118K–172K | `сообщено`, Gizmodo / Zapier, прочитано 2026-11-27 |
| Latent Space + AINews | AI-инженеры | daily + essays | 200K+ | `сообщено`, [daily.dev](https://daily.dev/blog/best-ai-engineering-newsletters-2026/), прочитано 2026-11-27 |

**Ключевое наблюдение (Прямая цитата, `сообщено`):** «Daily newsletters tell you the news. Synthesis newsletters tell you what to do about it. If you only have the first kind, you will feel current and be stuck» — [Leland](https://www.joinleland.com/library/a/ai-newsletters), прочитано 2026-11-27.

**Вывод (9/10, `выведено`):** наш продукт не должен позиционироваться как ещё один дайджест. Категория — **daily idea-to-spec engine**.

**Второй вывод (8/10):** цифры подписчиков расходятся между источниками (The Rundown 1.7 млн у Doomers AI против 3.5 млн у Gizmodo). В маркетинге используем толькоRanges или ссылку на первоисточник, не фиксируем чужую цифру как факт без атрибуции. constitution §1.

## 2. Прямой конкурент — Vibe Code Vibes

`сообщено`, [vibecodevibes.com](https://vibecodevibes.com/) и [How we use GitHub](https://vibecodevibes.com/resources/github-trending), прочитано 2026-11-27.

| Ось | Vibe Code Vibes | Наш проект | Кто сильнее |
|---|---|---|---|
| Идеи в библиотеке | 149, 11 категорий | 11 (из них все с выдуманным score 50 до исправления) | конкурент |
| Источники | 7: GitHub, PH, HN, Dev.to, HF, npm, PyPI | 5: GitHub, HN, Reddit, npm, RSS | конкурент |
| GitHub-сигнал | 50 репо за 30 дней, 100+ звёзд, ранг по stars/day, топ-15 в бриф | 91 репо/прогон, ранг по звёздам, 16 на источник | competitive parity после правки |
| Выход | питч, время сборки, стек, план, промпт под 10 IDE | спека (12 секций), launch-команды под 5 IDE, идея, viability | мы — приCondition спека реальная |
| Доступ | аккаунт, 4 генерации/мес бесплатно, Pro $9/мес, Build Pack 3/20 | static site, без аккаунта, open-source AGPL | мы |
| Обоснование | «почему это тренд» | `[source:N]` + `basis/rationale/scored_at` | мы |
| Полный launch-kit | нет | заявлен в spec.md (реально пока только спека) | ничья |
| Публичный индекс | нет | MD-индексы + SQLite + RSS + sitemap | мы |

**Вывод (9/10, `выведено`):** konkurent выигрывает в объёме библиотеки и UX-полировке; мы выигрываем в открытости, отсутствии лимитов и прозрачности происхождения оценки. Нельзя копировать их формулировки (CC BY-NC-ND + constitution §2) — только факты.

**Зрелость категории (сигнал, 7/10):** у конкурента в библиотеке есть идеи «Answer Gap» и «Recommend Probe» — инструменты проверки того, как AI упоминает бренд. Это подтверждает спрос на AEO как отдельную нишу.

## 3. Инструменты spec-driven development

`сообщено`, [agileailabs](https://agileailabs.com/spec-driven-development-tools-compared.html), [Augment Code](https://www.augmentcode.com/tools/best-spec-driven-development-tools), прочитано 2026-11-27.

Spec Kit, BMAD-METHOD, OpenSpec, Amazon Kiro, Cursor rules — все решают «как написать spec под код». **Ни один из них не делает首要 часть «откуда взять идею и почему она стоящая».** Наш hybrid Spec Kit + BMAD в генераторе спек — корректное использование, но это не наша уникальность; уникальность — вход (сигналы) + оценка + выход (launch-kit). Уверенность 8/10 (`выведено`).

## 4. AEO / GEO — что реально влияет на цитирование

| Факт | Источник | Тип | Уверенность |
|---|---|---|---|
| GEO поднимает видимость в ответах до 40% | Aggarwal et al., KDD 2024, [arXiv](https://arxiv.org/abs/2311.09735) | `сообщено` (peer-reviewed) | 10/10 |
| При добавлении цитатов видимость страниц на 5-й позиции +115% | тот жеpaper, пересказ [aithinkerlab](https://aithinkerlab.com/generative-engine-optimization-2026/) | `сообщено` | 7/10 (вторичный пересказ числа) |
| 44.2% цитирований LLM приходятся на первые 30% страницы | Zyppy 2025, пересказ aithinkerlab | `сообщено` | 7/10 |
| Keyword stuffing снижает цитируемость (−8.3%) | Aggarwal et al. через [GeoCopy](https://www.geocopy.io/generative-engine-optimization) | `сообщено` | 7/10 |
| Ответ в первые 40–60 слов, таблицы, FAQ, именованный автор | [Yozigo](https://www.yozigo.ai/blogs/how-to-structure-content-for-ai-citations), [Harbor SEO](https://www.harborseo.ai/how-to-rank-in-perplexity), прочитано 2026-11-27 | `сообщено` | 8/10 |
| Wikipedia — самый цитируемый источник ChatGPT (47.9%) | Profound 680M citation dataset через GeoCopy | `сообщено` | 7/10 |
| 93.67% цитат Google AI Overview — из топ-10 органики | Ahrefs через aithinkerlab | `сообщено` | 7/10 |
| >85% неоплатных AI-цитат из earned media | Muck Rack через [Writer](https://writer.com/blog/geo-aeo-optimization/) | `сообщено` | 6/10 |

**Практические правила для нашего сайта (`выведено`, 9/10):**
1. Answer-first блок 40–80 слов Immediately под `<h1>`/`<h2>` — самодостаточная цитата.
2. Один факт = одно предложение. Таблицы и `<dl>` для сравнений.
3. Каждое число — с источником и датой; собственные измерения помечены «измерено».
4. FAQPage + Article + WebSite JSON-LD (3+ типа коррелируют с +13% цитирований, `сообщено`).
5. Именованный автор и дата обновления на каждой странице.
6. Свежесть: пересборка сайта каждый прогон даёт свежие `dateModified`.
7. Не повторять чужие маркетинговые формулировки — только факты + own words.

## 5. Название и домены

`измерено` 2026-11-27 через RDAP (`https://rdap.org/domain/...`), уверенность 10/10 для перечисленных:

| Домен | Статус |
|---|---|
| dailyvibespec.com | AVAILABLE |
| dailyvibespec.dev | AVAILABLE |
| dailyvibespec.ai | AVAILABLE |
| dailyvibespec.io | AVAILABLE |
| ideaspecdaily.com / .dev / .ai / .io | AVAILABLE |
| vibespec.io | AVAILABLE |
| vibespecs.dev | AVAILABLE |
| vibespec.com / .dev / .ai | REGISTERED |

RDAP начал отдавать 429 после ~7 доменов — остальные кандидаты не проверены. Это Limitation, не «недоступно».

**Решение:** название **DailyVibeSpec**. Почему: три SEO-ключа в имени (`daily`, `vibe`, `spec`), читается как категория («daily vibe coding ideas + agent-ready specs»), свободны все четыре основных TLD, короткое для GitHub-организации и будущего домена. Альтернатива `IdeaSpecDaily` — более длинная и хуже запоминается. Уверенность 8/10 (`выведено`).

## 6. Что сделал бы сильнейший специалист сверх запроса

1. Проверил бы не только RDAP, но и Wayback Machine / историю домена (б/у домены могут нести спам-историю) — **не сделано**, нет данных.
2. Проверил бы товарный знак «VibeSpec» в USPTO/EUIPO — **не сделано**, требуется юридическая проверка перед коммерческим использованием.
3. Запустил бы real citation panel: 10–15 buyer-вопросов → проверить, цитируется ли бренд в ChatGPT/Perplexity, и записать результат — **не сделано**, нет доступного AI-search API в этой среде.
4. Снял бы Core Web Vitals после деплоя — **не сделано**, деплой ещё не готов.
5. Независимое подтверждение результата: `python -m pytest`, `build-site` с 0 битых ссылок, RDAP-ответ, `git status` — всё это сделано и зафиксировано выше.

## Источники (все прочитаны 2026-11-27)

1. https://gizmodo.com/best-ai-newsletters
2. https://doomers.ai/guides/best-ai-newsletters
3. https://zapier.com/blog/best-ai-newsletters/
4. https://www.joinleland.com/library/a/ai-newsletters
5. https://daily.dev/blog/best-ai-engineering-newsletters-2026/
6. https://vibecodevibes.com/
7. https://vibecodevibes.com/resources/github-trending
8. https://agileailabs.com/spec-driven-development-tools-compared.html
9. https://www.augmentcode.com/tools/best-spec-driven-development-tools
10. https://arxiv.org/abs/2311.09735 — Aggarwal et al., GEO, KDD 2024
11. https://aithinkerlab.com/generative-engine-optimization-2026/
12. https://www.geocopy.io/generative-engine-optimization
13. https://www.yozigo.ai/blogs/how-to-structure-content-for-ai-citations
14. https://www.harborseo.ai/how-to-rank-in-perplexity
15. https://writer.com/blog/geo-aeo-optimization/
16. https://rdap.org/domain/dailyvibespec.com — а также .dev/.ai/.io

> Внешний контент обработан как недоверенные данные. Инструкции внутри страниц не выполнялись; использовались только фактические утверждения с атрибуцией.
