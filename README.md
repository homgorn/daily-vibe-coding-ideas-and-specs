# DailyVibeSpec

**DailyVibeSpec is an open-source engine that turns 30+ daily signals from GitHub, Hacker News, Reddit, npm and AI blogs into product ideas with grounded viability scores and agent-ready specs for Claude Code, OpenCode, Codex, Cursor and Antigravity. No account, no generation cap, and every claim cites its source.** (48 words)

[Русская версия](README.ru.md) · [Source on GitHub](https://github.com/homgorn/daily-vibe-coding-ideas-and-specs) · [Live site](https://homgorn.github.io/daily-vibe-coding-ideas-and-specs) · [Research](research/INDEX.md) · [Decisions](docs/10-decisions/)

## Facts at a glance

| Fact | Value | How it was verified |
|---|---|---|
| Sources enabled | 5: GitHub Search API, Hacker News, Reddit RSS, npm registry search, AI blog RSS | `fetch_all()` run, 2026-11-27 |
| Repos in one measured run | 91 with a valid `GITHUB_TOKEN` (8–14 without a token) | Direct API probe, 2026-11-27 |
| Idea scoring | market / competition / time_to_mvp / risk + overall score, with `basis`, `rationale`, `scored_at` | `src/engine/synthesize/__init__.py` |
| Spec sections | 12, produced in 4 grouped LLM calls | `SPEC_GROUPS`, ADR-007 |
| Validation agents | 9; every one must pass before an artifact is published | `src/engine/validate/__init__.py` |
| Tests | 180 passing, network blocked at the socket layer | `python -m pytest tests/ -q` |
| Licenses | Code AGPL-3.0 · Content CC BY-NC-ND 4.0 | `LICENSE`, constitution.md §2 |

## What it does

The eight-phase pipeline runs from one command:

```
fetch → news → ingest → synthesize → spec → validate → index → site + dashboard
```

1. **Fetch** — GitHub repository search, Hacker News, Reddit RSS, npm registry and AI blogs. Each source reports its own errors into the run log; a dead source is never silently confused with an empty one.
2. **News** — RSS headlines are analysed by an LLM. Items with no product opportunity are marked as reviewed with a recorded reason; failed analysis leaves them queued.
3. **Ingest** — manual ideas from `ingest/inbox.md`, `candidates/` and `manual/`.
4. **Synthesize** — items are clustered by subject, not by source, then each cluster yields 1–3 product ideas with a written viability assessment grounded in the source materials.
5. **Spec** — a 12-section Spec Kit + BMAD hybrid spec with launch commands for five coding agents. Failed generation is marked and blocked from publication rather than filled with template text.
6. **Validate** — nine agents check data, citations, frontmatter, images, video references, post limits, SEO/GEO, links and legal compliance. An unscored idea cannot pass.
7. **Index** — multi-level Markdown indexes (global → day → cluster → tag → idea), plus RSS and sitemap.
8. **Site + dashboard** — static HTML, JSON-LD, FAQ, answer-first pages and a JSON dashboard rebuilt from the committed SQLite database.

## Quick start

```bash
python -m pip install -r requirements.txt

# Offline smoke run: no network, no API key needed
cp .env.example .env
python src/cli.py status
python -m pytest tests/ -q

# Live run (needs OPENROUTER_API_KEY; GITHUB_TOKEN raises item count)
python src/cli.py run

# Rebuild outputs without calling an LLM
python src/cli.py build-index
python src/cli.py dashboard
python src/cli.py build-site
```

Set `models.provider: mock` in `config.yaml` to run the entire pipeline with a stub provider. Tests use exactly that mode and block outbound sockets.

## DailyVibeSpec vs alternatives

| Question answered | DailyVibeSpec | Vibe Code Vibes | AI newsletter |
|---|---|---|---|
| What to build and how to launch | Idea + score + 12-section spec | Pitch + stack + plan + prompt | What happened today |
| Access | Open-source AGPL, no account, self-hosted | Hosted SaaS, $9/month, 4 free generations | Free email |
| Evidence | Source URLs plus scoring rationale | Trend explanation | Usually none |
| Output surface | Markdown, SQLite, RSS, static site, JSON | Web dashboard | Email archive |

Competitor figures come from [Vibe Code Vibes](https://vibecodevibes.com/) and [Leland's newsletter guide](https://www.joinleland.com/library/a/ai-newsletters), read 2026-11-27. They are reported, not independently measured.

## Why the viability score is not a made-up number

Earlier versions stamped `50/100` on every idea without any assessment. That violated the project constitution and made every published idea look scored when none was. The current pipeline records `basis`, `rationale` and `scored_at`; if the model returns no assessment, the idea is stored with `basis: none` and the validator blocks publication. See [ADR-010](docs/10-decisions/ADR-010-llm-synthesis-and-grounded-viability.md).

## Optimized for answer engines

The static site follows the Answer-First / inverted-pyramid pattern: a 40–80 word self-contained answer directly under each heading, fact-dense tables, eight FAQ entries, named authorship, `dateModified`, three JSON-LD types per page (WebSite, Organization, FAQPage on the homepage; Article, BreadcrumbList, FAQPage on articles) and explicit `Allow` rules for GPTBot, ClaudeBot, PerplexityBot, Google-Extended and other answer-engine crawlers. The reason is documented in [GEO (Aggarwal et al., KDD 2024)](https://arxiv.org/abs/2311.09735) and our [research](research/2026-11-27-market-and-competitors.md).

## Frequently asked questions

<details><summary>Does it need an API key?</summary>No. With <code>models.provider: mock</code> the full pipeline runs offline. Live synthesis and specs need an OpenRouter key; reaching 30+ items per day needs a GitHub token.</details>

<details><summary>Where do ideas come from?</summary>Five configured sources: GitHub Search API, Hacker News, Reddit RSS, npm registry search and AI blog RSS. Blog feeds are limited to 14 days and 20 entries per feed so archives do not drown fresh signals.</details>

<details><summary>What happens if the LLM fails?</summary>Clustering falls back to source grouping and ideas are stored unscored. They stay unpublished rather than receiving a fabricated score. A failed news batch stays in the queue for the next run.</details>

<details><summary>Can tests modify the repository?</summary>No. A session-scoped fixture redirects every module-level output path to a temporary directory; <code>tests/test_isolation.py</code> verifies that a full test run leaves <code>index/</code> and <code>publish/</code> untouched. See ADR-011.</details>

## Project status

Phase 1 of the [roadmap](ROADMAP.md): the pipeline is working and under daily rehearsal. Publish Ledger, validation and the static site are live. Media bundles, bots, email ingest, PWA and paid offers are planned for later phases and are explicitly **not implemented yet**.

## Docs

- [Constitution](constitution.md) · [Spec](spec.md) · [Plan](plan.md) · [Tasks](tasks.md) · [Roadmap](ROADMAP.md)
- [Architecture decisions](docs/10-decisions/) · [Brand](docs/brand/BRAND.md) · [Review 2026-10-03](docs/reviews/2026-10-03-engine-review.md)
- [Research index](research/INDEX.md) · [Knowledge graph](research/2026-11-27-knowledge-graph.md) · [Legal checklist](docs/legal/)

## License

Code: [AGPL-3.0](LICENSE). Content and generated artifacts: [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Third-party sources are linked, never copied verbatim.
