# Legal checklist — обязательный гейт публикации

**Answer-first:** Ни один артефакт не публикуется, пока этот чек-лист не пройден. constitution.md §5 требует еженедельного обновления чек-листа и запрещает публикацию без него. До 2026-11-27 каталог `docs/legal/` был пуст при 10 опубликованных спеках — гейта не существовало. Уверенность 10/10 (`измерено`, `git show HEAD:docs/legal/`).

## Статус (2026-11-27)

| Пункт | Состояние | Доказательство |
|---|---|---|
| Авторские права: код AGPL-3.0, контент CC BY-NC-ND 4.0 | PASS | `LICENSE`, `README.md`, footer сайта |
| Чужой контент не копируется дословно | PASS | генераторы работают по `[source:N]`, промпты содержат grounding rules |
| Каждое утверждение имеет источник | PASS | `check_data_agent`, `check_viability`; not-scored идеи блокируются |
| Битые внешние ссылки = FAIL | ЧАСТИЧНО | `check_links` возвращает errors, но `validate.link_check_online` по умолчанию `false`; в CI нет сети |
| AI-дисклейтер (EU AI Act) | WARN | `check_legal` добавляет warning, не блокирует |
| Инвестиционные дисклеймеры | PASS | `check_legal` блокирует «investment opportunity», «revenue projection» без disclaimer |
| Товарный знак BMAD™ | WARN | warning при отсутствии `™` |
| GDPR / персональные данные | PASS (N/A) | движок не собирает PII; email-ингест не реализован |
| CAN-SPAM / правила рассылок | N/A | рассылок нет |
| Платформенные правила (YouTube synthetic media, Meta Ads) | N/A |Modules не реализованы |
| Еженедельное обновление правил | FAIL | автоматического обновления нет; запускать вручную по понедельникам |
| Запись в Publish Ledger | PASS | `src/engine/publish/ledger.py`, `record_publish` в фазе VALIDATE |

## Процедура перед публикацией

1. `python -m pytest tests/ -q` — все тесты зелёные.
2. `python src/cli.py validate --dir publish/en/ideas` и `--dir publish/en/specs` — 0 FAIL.
3. Включить `validate.link_check_online: true` в `config.yaml` и прогнать `validate --links` для внешних URL.
4. Проверить `docs/legal/` на дату: если старше 7 дней, обновить таблицу выше.
5. `python src/cli.py build-site` — `broken links: 0`.
6. `python src/cli.py status` — `publish_ledger` содержит записи по каждой публикации.

## Открытые вопросы

- EU AI Act: достаточно ли footer «Built by Daily Vibe Engine + AI-generated», или нужен явный тег на каждой странице? Решение владельца; текущий гейт — warning.
- Товарный знак «VibeSpec» не проверен в USPTO/EUIPO (рисерч 2026-11-27). Перед коммерческим использованием — юридическая проверка.
- Домен `dailyvibespec.com` свободен по RDAP, но история домена (Wayback) не проверена.

## Источники

- [constitution.md](../constitution.md) §2, §5
- [ADR-012](../10-decisions/ADR-012-validation-gate-realism.md)
- [research/2026-11-27-market-and-competitors.md](../../research/2026-11-27-market-and-competitors.md)

> Проверять еженедельно, по понедельникам. Последнее обновление: 2026-11-27.
