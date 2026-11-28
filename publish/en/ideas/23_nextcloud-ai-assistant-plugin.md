---
idea_id: 23
title: "Nextcloud AI Assistant Plugin"
summary: "A Nextcloud app that connects a self-hosted llama.cpp server to Nextcloud Office, enabling private document summarization, drafting, and Q&A inside the desktop app and web UI."
origin: research
status: new
viability_score: 66
viability_confidence: 55
viability_basis: llm
viability_rationale: "Nextcloud's existing app ecosystem and the desktop app launch show momentum, but materials don't reveal API readiness for third-party AI plugins or user demand for on-prem AI in Office. MVP uses llama.cpp HTTP server + Nextcloud AppAPI — 3-4 weeks."
tags: ["nextcloud", "local-llm", "productivity", "self-hosting", "local llm", "llama.cpp"]
related: []
date: 2026-11-28
---

## Idea

A Nextcloud app that connects a self-hosted llama.cpp server to Nextcloud Office, enabling private document summarization, drafting, and Q&A inside the desktop app and web UI.

### Problem

Nextcloud Office Desktop brings collaborative editing to the desktop [source:2], but lacks integrated AI. Self-hosters running local LLMs [source:0] have no native bridge to their files, forcing copy-paste workflows.

### Viability

- score: 66/100 (confidence 55%)
- market: 70
- competition: 60
- time to MVP: 75
- risk: 60
- rationale: Nextcloud's existing app ecosystem and the desktop app launch show momentum, but materials don't reveal API readiness for third-party AI plugins or user demand for on-prem AI in Office. MVP uses llama.cpp HTTP server + Nextcloud AppAPI — 3-4 weeks.

### Topics

nextcloud, local-llm, productivity, self-hosting, local llm, llama.cpp
