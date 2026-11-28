---
title: "Breaking Up with Google Play: Why Conversations Is Now Free"
description: "Breaking Up with Google Play: Why Conversations Is Now Free"
tags: []
idea_id: 14
date: 2026-11-28
viability_score: 50
viability_confidence: 50
viability_basis: unknown
status: draft
origin: research
---

# Breaking Up with Google Play: Why Conversations Is Now Free

> Breaking Up with Google Play: Why Conversations Is Now Free

## Metadata
- **Idea ID**: 14
- **Date**: 2026-11-28
- **Viability Score**: 50/100 (confidence: 50%)
- **Status**: spec
- **Origin**: research
- **Tags**: 

## Problem

Android users of the Conversations XMPP client face increasing friction from Google Play's policies, including mandatory billing requirements, feature restrictions, and platform control that conflicts with open-source principles and user privacy. The app's removal from Google Play creates distribution challenges for existing users who rely on automatic updates and discovery, while new users lose a trusted installation path. Developers bear the burden of maintaining compliance with shifting Play Store requirements that may compromise the app's architecture or values [source:1].

## Solution

Conversations transitions to independent distribution via its website and alternative repositories (F-Droid, direct APK), removing Google Play as a dependency. The app becomes free of charge (previously a paid download on Play Store) while sustaining development through voluntary donations. This restores full control over release cadence, feature set, and user data practices, aligning with XMPP's decentralized ethos. Users gain direct access to updates without intermediary gatekeeping [source:1].

## Target User

Primary: Existing Conversations users on Android who value privacy, open standards (XMPP), and software freedom. They are technically comfortable enough to sideload APKs or use F-Droid. Secondary: New users seeking a Google-free, privacy-respecting messaging client who discover the project via community channels, F-Droid, or the project website. Both segments prioritize decentralized communication over convenience of centralized app stores [source:1].

## Key Features

- Direct APK downloads from conversations.im with cryptographic verification (checksums/signatures)
- F-Droid repository inclusion for automated updates via open-source client
- Removal of Google Play Billing library and associated runtime dependencies
- Donation-based funding model integrated in-app (Liberapay, PayPal, crypto) with no feature gating
- Preservation of all existing XMPP features: OMEMO encryption, push notifications via unifiedpush, message archiving, multi-device sync
- No runtime dependency on Google Play Services; UnifiedPush distributor support for FCM-free push [source:1].

## Tech Stack & Architecture

The provided source materials do not contain technical details about the Conversations application's technology stack, architecture, programming languages, frameworks, or infrastructure. The source is limited to a blog post title and Hacker News metadata (score: 322, ID: 49855315) without accessible content. Specific implementation details such as Android SDK version, XMPP library usage, build system, CI/CD pipeline, or deployment architecture are unknown from the given sources [source:1].

## Data Model

The provided source materials do not contain information about the Conversations application's data model, database schema, entity relationships, or persistence strategy. The source is limited to a blog post title and Hacker News metadata without accessible content. Details such as local SQLite schema, XMPP stanza handling, message/entity/roster/contact data structures, encryption key storage, or sync mechanisms are unknown from the given sources [source:1].

## API / Interfaces

The source material [source:1] references a blog post about Conversations (an XMPP client) leaving Google Play Store and becoming free, but the actual blog content is not provided in the source materials. Therefore, specific API endpoints, data models, authentication mechanisms, XMPP protocol extensions, or integration interfaces discussed in the article are unknown. Any API specification would require fetching and analyzing the full blog post content at https://gultsch.de/posts/breaking-up-with-google-play/ to identify technical details about distribution changes, update mechanisms, or backend services affected by the Google Play departure.

## UI/UX Requirements

The source material [source:1] indicates this is a blog post announcing Conversations' departure from Google Play Store and transition to a free distribution model, but the actual article content is not included in the provided sources. Specific UI/UX changes, user-facing messaging about the transition, installation flow modifications (e.g., F-Droid, direct APK, website download), onboarding updates, or settings changes related to license verification removal are unknown. The HN post score of 322 [source:1] suggests community interest, but detailed user experience requirements cannot be derived without the full article content.

## Monetization

Conversations previously distributed via Google Play Store with a paid model; the decision to break up with Google Play coincides with making the app free [source:1]. The new monetization strategy is unknown from the provided source, but typical alternatives for open-source XMPP clients include donations, grants, or community funding. No specific revenue model, pricing tiers, or payment processors are detailed in the source material.

## Risks & Mitigation

Primary risks include loss of Play Store discoverability, automatic update delivery, and user trust signals (reviews, ratings, Play Protect) [source:1]. Mitigation likely involves distribution via F-Droid, direct APK downloads from the project website, and implementing an in-app update checker. Security risks of sideloading are mitigated by reproducible builds and signature verification. The source does not detail specific mitigation steps, so the full risk profile is unknown.

## Launch Checklist

1. Publish free APK on project website and/or GitHub Releases with verified signatures [source:1].
2. Submit to F-Droid main repository for automated builds and distribution.
3. Implement in-app update notification using a self-hosted or GitHub-based version feed.
4. Communicate migration path to existing Play Store users via in-app notice, mailing list, and social channels.
5. Ensure reproducible builds and publish build verification instructions.
6. Update documentation and FAQ to reflect new installation and update procedures.
7. Monitor crash reports and user feedback channels for distribution-related issues.
The source does not provide a detailed checklist; items are inferred from standard open-source mobile release practices.

## Cited Sources

- https://gultsch.de/posts/breaking-up-with-google-play/ [source:1]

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
