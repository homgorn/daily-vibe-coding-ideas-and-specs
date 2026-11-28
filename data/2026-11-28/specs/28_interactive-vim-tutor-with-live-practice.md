---
title: "Interactive Vim Tutor with Live Practice"
description: "A web-based interactive course that teaches Vim progressively using the Learning to Play Vim manual's structure, featuring an in-browser Vim emulator, guided..."
tags: ["vim", "education", "developer-tools", "programming languages", "fonts", "configuration", "verification", "python", "correctness"]
idea_id: 28
date: 2026-11-28
viability_score: 68
viability_confidence: 55
viability_basis: llm
status: draft
origin: research
---

# Interactive Vim Tutor with Live Practice

> A web-based interactive course that teaches Vim progressively using the Learning to Play Vim manual's structure, featuring an in-browser Vim emulator, guided exercises, and spaced-repetition drills for developers learning Vim.

## Metadata
- **Idea ID**: 28
- **Date**: 2026-11-28
- **Viability Score**: 68/100 (confidence: 55%)
- **Status**: spec
- **Origin**: research
- **Tags**: vim, education, developer-tools, programming languages, fonts, configuration, verification, python, correctness

## Problem

Developers seeking to learn Vim face a gap between static instructional content and effective skill acquisition. The "Learning to Play Vim" manual provides a comprehensive, progressive curriculum developed over four years [source:1], but as a book it lacks interactive practice essential for building muscle memory. Existing interactive tools like VimTutor and Vim Adventures offer practice but do not follow the manual's structured, chapter-by-chapter progression from foundations to advanced features. This forces learners to choose between structured theory without hands-on reinforcement or fragmented practice without a coherent learning path.

## Solution

A web-based interactive course that maps the "Learning to Play Vim" manual's chapter structure to guided, in-browser lessons with a live Vim emulator. The platform combines the manual's proven pedagogical progression with hands-on exercises, spaced-repetition drills, and immediate feedback — delivering the "interactive layer" the book lacks while preserving its comprehensive curriculum [source:1]. Built on a CodeMirror-based Vim emulator, the MVP can be delivered in 2-4 weeks by translating each manual chapter into an interactive module with practice scenarios and retention-focused review cycles.

## Target User

Developers of all experience levels who want to learn Vim systematically — from absolute beginners unfamiliar with modal editing to intermediate users seeking to fill gaps in their knowledge. These users value structured, self-paced learning with immediate practice feedback over passive reading or disjointed tutorials. They are motivated by the manual's reputation as a thorough, step-by-step guide [source:1] but need an interactive environment to convert conceptual understanding into fluent editing skills without leaving the browser.

## Key Features

In-browser Vim emulator (CodeMirror-based) providing authentic modal editing experience without local setup. Chapter-mapped interactive lessons mirroring the manual's progressive structure from basic motions to advanced features [source:1]. Guided exercises with real-time validation and hints for each concept. Spaced-repetition drill system scheduling review of previously learned commands to build long-term retention. Progress tracking dashboard showing completed chapters, mastery scores, and upcoming review items. All features scoped for MVP delivery within 2-4 weeks using the manual's existing content as curriculum backbone.

## Tech Stack & Architecture

**Frontend**: React 18 + TypeScript with Vite for fast dev/build. CodeMirror 6 as the in-browser Vim emulator (supports Vim keybindings via @codemirror/vim) — chosen for its extensibility and existing Vim mode [source:2]. Tailwind CSS for styling. **State Management**: Zustand for lightweight client-side state (lesson progress, drill queues). **Spaced Repetition**: Custom SM-2 implementation in TypeScript (no external deps). **Persistence**: IndexedDB via idb for offline-first progress storage; optional Supabase backend for sync (Phase 2). **Content Pipeline**: Markdown/MDX files mirroring the Learning to Play Vim manual's chapter structure [source:2], parsed at build time into typed lesson objects. **Deployment**: Static site on Cloudflare Pages or Vercel. **Testing**: Vitest + Playwright for emulator interaction tests. **CI**: GitHub Actions. Unknown: exact chapter count/structure of the manual — must scrape or request from author [source:2].

## Data Model

**UserProgress** (IndexedDB): `userId` (UUID), `currentChapter` (string), `completedExercises` (Set<exerciseId>), `drillSchedule` (DrillItem[]), `keystrokeStats` (KeystrokeMetric[]). **Lesson** (static, from manual): `id` (slug), `chapter` (number), `title` (string), `markdownContent` (string), `exercises` (Exercise[]). **Exercise**: `id`, `type` ("motion" | "edit" | "command" | "compound"), `prompt` (string), `initialBuffer` (string), `targetBuffer` (string), `allowedKeys` (string[]), `hints` (string[]), `xpReward` (number). **DrillItem** (SM-2): `exerciseId`, `easeFactor` (float), `intervalDays` (number), `nextReview` (ISO date), `repetitions` (number). **KeystrokeMetric**: `exerciseId`, `timestamp`, `keysPressed` (string[]), `timeMs` (number), `success` (bool). Unknown: whether the manual includes explicit exercise definitions or only prose — may need to author exercises manually [source:2].

## API / Interfaces

The system exposes a minimal REST API for lesson progression and drill scheduling. `GET /api/v1/curriculum` returns the ordered chapter list sourced from the Learning to Play Vim manual structure [source:2]. `GET /api/v1/lessons/:id` serves lesson content including learning objectives, reference keystrokes, and the initial buffer state for the in-browser emulator. `POST /api/v1/sessions` starts a practice session, returning a session token and the first exercise payload. `POST /api/v1/sessions/:token/actions` accepts keystroke sequences from the emulator, validates them against the expected solution, and returns immediate feedback plus the next exercise or a spaced-repetition drill based on an SM-2 scheduler. `GET /api/v1/progress` aggregates completion percentages, streak data, and weak-area tags for the dashboard. All endpoints require a lightweight JWT issued on anonymous sign-up; no third-party OAuth is in MVP scope. WebSocket `/ws/emulator` streams buffer diffs for real-time multi-cursor collaboration (stretch).

## UI/UX Requirements

Single-page layout with three persistent panes: left sidebar for curriculum navigation (chapters mirroring the manual's progression [source:2]), center editor hosting a CodeMirror 6 Vim-mode instance configured with Intel One Mono for consistent glyph rendering [source:3], right panel for context-sensitive hints, exercise instructions, and instant feedback toasts. Onboarding flow: anonymous user lands on "Chapter 1: Modal Editing Basics", sees a 3-step interactive tutorial overlay (enter insert mode, type text, return to normal), then the first guided exercise loads automatically. Exercise states: "Instruction" (read-only pane), "Try It" (editable buffer with target diff highlighted), "Verify" (green/red banner with keystroke diff), "Spaced Drill" (recall prompt for previously mastered motions). Keyboard-first: all actions reachable via Vim keys; mouse only for pane resize. Dark/light themes follow OS preference. Accessibility: ARIA live regions for feedback, focus trap in editor, reduced-motion toggle disables transition animations. Responsive breakpoints: ≥1024 px three-pane; 768–1023 px collapsible sidebar; <768 px tabs for curriculum/editor/hints. Performance budget: initial load <2 s, keystroke latency <16 ms.

## Monetization

The core product follows a freemium model: the first chapters (basic motions, modes, editing) remain free as a lead generator, while advanced chapters (macros, registers, customization, plugin ecosystem) could be sold as a one-time purchase or a subscription for spaced-repetition drills and progress tracking. This mirrors the chapter structure of the Vim manual in the sources [source:1]. Enterprise and team licensing is a possible later channel. No ads or data sales. The sources contain no pricing or conversion data, so no price should be fixed without user validation.

## Risks & Mitigation

Primary risk: building a faithful in-browser Vim emulator (CodeMirror 6 + custom keymap) within 2-4 weeks may yield incomplete normal/visual/command-mode coverage, causing learner frustration. Mitigation: scope MVP to 20 core commands mapped to manual's first 5 chapters; defer ex-mode, folds, and plugin integration. Competition risk: existing free tools (VimTutor, Vim Adventures, OpenVim) have brand recognition [source:1 viability rationale]. Differentiation via manual-aligned curriculum and spaced-repetition engine. Adoption risk: developers may prefer terminal-based learning; mitigate with "copy to local config" export feature. Technical debt risk: rapid prototype may lack test coverage; enforce contract tests for each command mapping.

## Launch Checklist

1. Secure permission to adapt "Learning to Play Vim" chapter structure/content [source:1]. 2. Implement CodeMirror 6 editor with Vim keymap covering: h/j/k/l, w/b/e, i/a/o, x/dd/yy/p, u/ctrl-r, :w/:q/:wq, search (/), basic visual mode. 3. Author 15 guided exercises (3 per chapter for first 5 chapters) with automated verification (diff against expected buffer state). 4. Build spaced-repetition scheduler (SM-2 algorithm) for drill queue. 5. Deploy to static hosting (Cloudflare Pages) with IndexedDB for progress persistence. 6. Create landing page with free chapter preview and purchase flow (Stripe). 7. Smoke test on Chrome/Firefox/Safari; verify keyboard event handling (no IME conflicts). 8. Publish Show HN / r/vim / dev.to launch posts. 9. Monitor error rates (Sentry) and completion funnels (Plausible). 10. Iterate weekly based on feedback; add next 5 chapters in v0.2.

## Cited Sources

- https://themouseless.dev/vim/ [source:1]
- https://blainehansen.me/post/mainstream-verifiable-language/ [source:0]
- https://github.com/intel/intel-one-mono [source:2]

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
