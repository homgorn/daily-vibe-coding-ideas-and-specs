---
title: "Nextcloud AI Assistant Plugin"
description: "A Nextcloud app that connects a self-hosted llama.cpp server to Nextcloud Office, enabling private document summarization, drafting, and Q&A inside the deskt..."
tags: ["local-llm", "amd-gpu", "desktop-app", "self-hosting", "local llm", "llama.cpp", "nextcloud", "productivity", "appliance"]
idea_id: 23
date: 2026-11-28
viability_score: 66
viability_confidence: 55
viability_basis: llm
status: draft
origin: research
---

# Nextcloud AI Assistant Plugin

> A Nextcloud app that connects a self-hosted llama.cpp server to Nextcloud Office, enabling private document summarization, drafting, and Q&A inside the desktop app and web UI.

## Metadata
- **Idea ID**: 23
- **Date**: 2026-11-28
- **Viability Score**: 66/100 (confidence: 55%)
- **Status**: spec
- **Origin**: research
- **Tags**: local-llm, amd-gpu, desktop-app, self-hosting, local llm, llama.cpp, nextcloud, productivity, appliance

## Problem

Nextcloud Office users lack integrated, private AI assistance for document summarization, drafting, and Q&A without relying on external cloud APIs. Growing interest in self-hosted AI is evident from community discussions [source:0], while AMD GPU owners seek optimized local inference via llama.cpp forks [source:1]. Nextcloud's new desktop Office app [source:2] expands the surface for such features, but no native plugin currently bridges a self-hosted llama.cpp server to the Office editing experience.

## Solution

A Nextcloud app that connects a self-hosted llama.cpp HTTP server to Nextcloud Office (both web UI and desktop app), enabling on-premises document summarization, drafting assistance, and contextual Q&A. The plugin uses Nextcloud's AppAPI to inject AI actions into the Office toolbar and context menus, routing prompts to the local llama.cpp instance so document content never leaves the user's infrastructure.

## Target User

Self-hosting enthusiasts and privacy-conscious organizations already running Nextcloud who want AI-powered document workflows without data egress. Includes users with AMD GPUs leveraging the AMD-specific llama.cpp fork [source:1] for accelerated inference, and teams adopting the Nextcloud Office desktop app [source:2] who expect feature parity between web and local editing.

## Key Features

- Nextcloud AppAPI integration adding AI actions (summarize, draft, ask) to Office toolbar and right-click menus in web and desktop apps.
- Configurable connection to a self-hosted llama.cpp HTTP server (local or LAN) with model selection and parameter tuning.
- Document-context awareness: selected text or whole document sent as prompt context for summarization, continuation, or Q&A.
- AMD GPU optimization path via the AMD-specific llama.cpp fork [source:1] for ROCm/HIP acceleration.
- Streaming responses rendered inline in the Office editor with accept/reject/diff controls.
- Admin settings for server URL, authentication, rate limits, and data retention policies.
- MVP scope: core summarization, drafting, and Q&A flows; desktop app parity; AMD GPU docs.

## Tech Stack & Architecture

The MVP centers on a Nextcloud app that bridges the Nextcloud Office desktop app and web UI to a self-hosted llama.cpp HTTP server [source:3]. The app uses the Nextcloud AppAPI for integration points inside Office documents [source:3]. The llama.cpp server runs locally, with an AMD-optimized fork available for ROCm/HIP acceleration on AMD GPUs [source:2]. Communication is HTTP/JSON between the Nextcloud app and llama.cpp; no external cloud dependencies. The desktop app is Electron-based per Nextcloud's announcement [source:3]. Unknown: exact AppAPI endpoints for Office document access, authentication flow between Nextcloud and llama.cpp, WebSocket vs REST for streaming, and whether the app bundles a model or expects a pre-running llama.cpp server.

## Data Model

Core entities: DocumentContext (selected text or whole document content sent to llama.cpp), PromptTemplate (summarize, draft, Q&A variants), CompletionRequest (model, temperature, max_tokens, stream flag), CompletionResponse (generated text, token usage, finish_reason), ServerConfig (llama.cpp base URL, model name, GPU layers, context window), UserSession (auth token, active document ID, conversation history). Conversation history stores alternating user/assistant messages per document session. Unknown: persistence schema (SQLite vs Nextcloud DB), encryption at rest for prompts/responses, multi-user isolation, document versioning integration, and whether embeddings/RAG are in scope for MVP.

## API / Interfaces

The plugin exposes a Nextcloud AppAPI endpoint (`/apps/aiassistant/api/v1`) that proxies requests to a self-hosted llama.cpp HTTP server (default `http://localhost:8080`). The llama.cpp server implements the OpenAI-compatible `/v1/chat/completions` and `/v1/completions` routes [source:1]. Document content is retrieved via the Nextcloud Office (Collabora Online) WOPI-like API — the plugin requests the current document text through the `Office` integration's `GetDocument` call, which is undocumented in the source materials [source:2]. Authentication uses the user's Nextcloud session token passed as `Authorization: Bearer <token>` to both the AppAPI and the llama.cpp server (if configured with auth). Streaming responses are delivered via Server-Sent Events (SSE) from llama.cpp to the frontend. Model management (list, pull, select) uses the llama.cpp `/v1/models` endpoint. The desktop app communicates over the same AppAPI via the Nextcloud Desktop Client's embedded WebView; no separate IPC is defined [source:2]. Rate limiting, context window truncation, and prompt templating are handled in the AppAPI layer. Exact Nextcloud Office API surface for text extraction and insertion is unknown from provided sources.

## UI/UX Requirements

A collapsible right sidebar panel in Nextcloud Office (web and desktop) titled "AI Assistant" provides three tabs: Summarize, Draft, and Q&A. The Summarize tab shows a one-click "Summarize Document" button that sends the full document text to the default model with a fixed prompt; the Draft tab offers a text input for instructions (e.g., "Write an executive summary") and inserts the streamed response at the cursor position; the Q&A tab maintains a chat history per document, allowing follow-up questions with context from prior turns. Model selection dropdown (populated from `/v1/models`) and temperature slider persist in user preferences. A privacy badge "Local: llama.cpp on AMD GPU" displays when the server reports AMD ROCm backend [source:1]. Streaming tokens appear in real time with a "Stop" button. Errors (model not loaded, context overflow, server unreachable) surface as inline toasts with retry actions. The desktop app mirrors the web UI exactly via the embedded Office WebView; no native menus or shortcuts are defined in the source materials [source:2]. Keyboard shortcuts (Ctrl+Shift+A to open sidebar) are proposed but not confirmed. Accessibility: ARIA labels, focus management, and high-contrast mode follow Nextcloud design guidelines (unknown specifics).

## Monetization

The provided sources do not specify monetization strategies for a Nextcloud AI Assistant Plugin. As a self-hosted, privacy-focused tool integrating llama.cpp with Nextcloud Office, potential models could include paid support tiers, enterprise appliance bundles (referencing AMD GPU optimization [source:2]), or premium features like advanced document Q&A — but all are speculative. No pricing, licensing, or revenue data appears in the source materials.

## Risks & Mitigation

Key risks include: (1) Nextcloud AppAPI readiness for third-party AI plugins is unknown — the Nextcloud Office Desktop app launch [source:3] shows momentum but does not confirm extensibility for LLM integration. (2) llama.cpp HTTP server stability and AMD GPU compatibility [source:2] may require version pinning. (3) User demand for on-prem AI in Office is unquantified; Hacker News interest in AI self-hosting [source:1] suggests enthusiasm but not validated product need. Mitigation: prototype AppAPI integration early, test against AMD llama.cpp fork, and survey Nextcloud admin communities before MVP.

## Launch Checklist

MVP (3–4 weeks): 1) Deploy llama.cpp HTTP server with AMD-optimized build [source:2] on same host as Nextcloud. 2) Build Nextcloud app using AppAPI to expose chat/summarize/draft actions in Office context menus (web + desktop app [source:3]). 3) Implement context passing (selected text, document metadata) to llama.cpp /completion endpoint. 4) Add streaming response rendering in Collabora Online iframe. 5) Package as .ncapp with admin settings for model path, GPU layers, and prompt templates. 6) Smoke test on Nextcloud Hub 8+ with Office Desktop app. 7) Document GPU memory requirements per model size.

## Cited Sources

[source:1] https://janlukas.blog/posts/ai-self-hosting
[source:2] https://devnull.land/amd-specific-llama-cpp
[source:3] https://nextcloud.com/blog/euro-office-comes-to-your-desktop-with-the-nextcloud-office-desktop-app/

## Launch Commands (Copy to IDE)

### Claude Code
```bash
claude -p "$(cat SPEC.md)"
```

### OpenCode
```bash
opencode run "$(cat SPEC.md)"
```

### Codex CLI
```bash
codex exec "$(cat SPEC.md)"
```

### Cursor
```bash
cursor agent -p "$(cat SPEC.md)"
```

### Antigravity
```bash
antigravity run "$(cat SPEC.md)"
```

---
*Generated by Daily Vibe Coding Engine — 2026-11-28*
