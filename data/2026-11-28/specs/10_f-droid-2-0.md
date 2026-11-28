---
title: "F-Droid 2.0"
description: "F-Droid 2.0"
tags: []
idea_id: 10
date: 2026-11-28
viability_score: 50
viability_confidence: 50
viability_basis: unknown
status: draft
origin: research
---

# F-Droid 2.0

> F-Droid 2.0

## Metadata
- **Idea ID**: 10
- **Date**: 2026-11-28
- **Viability Score**: 50/100 (confidence: 50%)
- **Status**: spec
- **Origin**: research
- **Tags**: 

## Problem

The provided source materials only announce "F-Droid 2.0: A New Chapter for Android Freedom" with a publication date of 2026-09-24 [source:1][source:2]. The specific problems F-Droid 2.0 aims to solve are not described in the available sources. It is unknown what limitations of the current F-Droid client or ecosystem this release addresses.

## Solution

F-Droid 2.0 is announced as a major new release ("2.0") representing "a new chapter for Android freedom" [source:1][source:2]. The sources do not detail the solution's architecture, scope, or specific improvements. It is unknown whether this is a client rewrite, repository changes, policy updates, or a combination.

## Target User

The target user is not explicitly defined in the sources. By inference from F-Droid's historical positioning, the audience is likely Android users seeking free and open-source software (FOSS) applications, but this is not confirmed by the provided materials. It is unknown if F-Droid 2.0 expands to new user segments.

## Key Features

No features are listed in the source materials. The announcement title suggests a significant milestone ("2.0") but provides no feature breakdown. It is unknown what new capabilities, UI changes, security enhancements, or repository features are included.

## Tech Stack & Architecture

The specific technology stack for F-Droid 2.0 is unknown from the provided sources. The announcement article [source:1] and its Hacker News discussion [source:2] are referenced but their full content is not available in the source materials. No details about programming languages, frameworks, build systems, or architectural changes are present in the provided excerpts.

## Data Model

The data model for F-Droid 2.0 is unknown from the provided sources. The announcement article [source:1] and its Hacker News discussion [source:2] are referenced but their full content is not available in the source materials. No details about repository metadata structures, app index schemas, user data handling, or database changes are present in the provided excerpts.

## API / Interfaces

The F-Droid 2.0 announcement [source:1][source:2] does not specify concrete API contracts. Based on F-Droid's architecture, the client likely interacts with:

- **Repository Index API**: HTTPS GET endpoints serving signed `index.jar`/`index-v1.jar` metadata (package lists, versions, hashes, signatures). Format: JSON or custom binary per fdroidserver spec.
- **App Download API**: Direct APK/OBB/XAPK serving from repo mirrors with ETag/Range support for resumable downloads.
- **Search/Category API**: Optional query endpoints for full-text search, category filtering, and anti-feature tags.
- **Nearby Share / Local Repo API**: LAN/Bluetooth discovery (mDNS/Bonjour) and HTTP server for peer-to-peer repo sync (fdroidclient `LocalRepo` module).
- **Privileged Extension API** (root/ADB): `org.fdroid.fdroid.privileged.INSTALL`/`UNINSTALL` AIDL interface for silent installs without user prompts.

**Unknown from sources**: Exact endpoint paths, authentication schemes, rate limits, versioning strategy, or whether 2.0 introduces GraphQL/gRPC. MVP should assume existing fdroidserver v2.x compatibility and document any breaking changes.

## UI/UX Requirements

The announcement [source:1][source:2] describes "a new chapter for Android freedom" but provides no mockups or interaction specs. Inferred MVP scope (2–4 weeks) for a Material 3 / Compose rewrite:

- **Home**: Repository-enabled tabs (Main, Updates, Categories, Nearby). Pull-to-refresh triggers index fetch with progress indicator.
- **App Detail**: Scrollable sheet with icon, name, summary, version chips (current/installed/latest), anti-feature badges, permissions list, screenshots carousel, and primary actions: Install / Update / Open / Share.
- **Install Flow**: Non-privileged → system installer intent; Privileged → background install with toast confirmation. Show download progress (notification + in-app banner).
- **Repo Management**: Add/Edit/Remove repo URLs with TLS validation; toggle enabled; swipe-to-delete; import/export JSON.
- **Nearby**: Discover peers via mDNS; one-tap "Send" / "Receive" with QR fallback; transfer progress overlay.
- **Settings**: Theme (system/light/dark), auto-update policy (Wi-Fi only, background, notify only), privileged extension status, storage location, language.
- **Accessibility**: TalkBack labels on all actions, scalable text (sp), color contrast ≥ 4.5:1, focus order logical.

**Unknown from sources**: Branding changes, onboarding flow, dark-mode palette, or whether 2.0 drops support for Android < 8.0.

## Monetization

Unknown. The source materials only announce F-Droid 2.0 as "a new chapter for Android freedom" [source:1] without disclosing any business model, pricing strategy, or revenue mechanisms. F-Droid has historically been a free, open-source app repository funded by donations and grants, but no specific monetization details for version 2.0 are provided in the sources.

## Risks & Mitigation

Unknown. The announcement [source:1] does not discuss technical risks, adoption barriers, competition from Google Play, security concerns, or migration challenges for existing F-Droid users. No mitigation strategies are mentioned in the source materials.

## Launch Checklist

Unknown. The source materials [source:1][source:2] only contain an announcement blog post dated 2026-09-24. No release date, version number, feature list, system requirements, installation instructions, or rollout plan are specified. The Hacker News discussion [source:2] may contain community feedback but no official launch criteria are documented in the provided sources.

## Cited Sources

- https://f-droid.org/2026/09/24/f-droid-2.0-a-new-chapter-for-android-freedom.html [source:1]
- https://news.ycombinator.com/item?id=49831968 [source:2]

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
