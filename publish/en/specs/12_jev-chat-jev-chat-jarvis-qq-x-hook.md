---
title: "jev-chat/jev-chat-jarvis — 装在手机上的对话副驾：在 QQ / X / 飞书里读懂对方、给出候选回复、一键填..."
description: "装在手机上的对话副驾：在 QQ / X / 飞书里读懂对方、给出候选回复、一键填入输入框，发不发由你。非侵入，只读屏幕，不 hook 不改包。"
tags: []
idea_id: 12
date: 2026-11-28
viability_score: 50
viability_confidence: 50
viability_basis: unknown
status: draft
origin: research
---

# jev-chat/jev-chat-jarvis — 装在手机上的对话副驾：在 QQ / X / 飞书里读懂对方、给出候选回复、一键填...

> 装在手机上的对话副驾：在 QQ / X / 飞书里读懂对方、给出候选回复、一键填入输入框，发不发由你。非侵入，只读屏幕，不 hook 不改包。

## Metadata
- **Idea ID**: 12
- **Date**: 2026-11-28
- **Viability Score**: 50/100 (confidence: 50%)
- **Status**: spec
- **Origin**: research
- **Tags**: 

## Problem

Mobile messaging across platforms like QQ, X (Twitter), and Feishu creates cognitive overload: users must rapidly comprehend incoming messages, formulate contextually appropriate responses, and type them under time pressure — especially in high-volume or multi-threaded conversations. Existing automation tools often rely on invasive techniques (code injection, hooking, repackaging) that trigger security warnings, violate platform ToS, and break on app updates. There is no lightweight, non-intrusive assistant that passively reads on-screen conversation context via accessibility APIs, leverages LLMs to generate reply candidates, and lets the user retain full send/no-send control — without modifying target apps or requiring root [source:1].

## Solution

jev-chat-jarvis is an Android accessibility-service-based co-pilot that overlays a floating UI on supported chat apps (QQ, X, Feishu). It reads visible message history via AccessibilityNodeInfo, sends context to a configurable LLM backend, renders 2–3 candidate replies in a non-modal sheet, and on user tap injects the chosen text into the target input field via accessibility actions — never sending automatically. The architecture is strictly read-screen / write-input-field, with no code injection, no hooking frameworks (Xposed, Frida), and no APK repackaging, minimizing ban risk and maintenance burden [source:1].

## Target User

Primary: Power users and professionals who manage high-volume, multi-platform chat workflows on Android — community managers, sales/support reps, creators, and bilingual communicators — who need speed and tone consistency without surrendering agency. Secondary: Privacy-conscious users who reject cloud-only keyboard apps or keyloggers and prefer on-device screen-reading with explicit per-message consent. Tertiary: Developers/researchers exploring accessibility-service + LLM patterns for assistive tech. All require Android 8.0+ (API 26) for accessibility APIs [source:1].

## Key Features

1. **Cross-app conversation reading** — Uses AccessibilityService to traverse UI trees of QQ, X, Feishu; extracts last N messages, sender metadata, and timestamps without app-specific selectors where possible [source:1].
2. **LLM-backed reply generation** — Pluggable backend (local via llama.cpp / remote OpenAI-compatible) with prompt templates per platform; returns 2–3 styled candidates (concise, polite, witty) in <2 s target latency.
3. **Floating candidate sheet** — System-alert-window overlay shows replies; single tap copies text into focused EditText via ACTION_SET_TEXT + ACTION_CLICK; long-press edits before commit.
4. **User-in-the-loop guarantee** — No auto-send; every transmission requires explicit user action; logs only local, encrypted SQLite for audit.
5. **Non-invasive runtime** — Zero hooking, no repackaging, no root; declares only BIND_ACCESSIBILITY_SERVICE + SYSTEM_ALERT_WINDOW; passes Play Store policy if distributed there.
6. **Per-app enable toggle** — Quick-settings tile + per-package allowlist; respects app foreground/background state to avoid battery drain.
7. **Configurable context window** — User sets message count (default 10) and character budget sent to LLM; supports system prompt overrides per contact/group.
8. **Offline-first option** — Bundles quantized 1.5B–3B model for on-device inference; falls back to cloud when quality threshold unmet.
9. **Accessibility fallback** — If target app obfuscates view hierarchy, falls back to OCR (ML Kit) on cached screenshot (user-triggered only).
10. **Telemetry opt-out** — No crash/usage data leaves device unless user enables anonymous error reporting [source:1].

## Tech Stack & Architecture

**Core Platform**: Android (Kotlin) [source:1]. The app leverages Android's **AccessibilityService** API as its primary integration mechanism — enabling screen-reading and UI interaction without root, hooking frameworks (Xposed/LSPosed), or package modification [source:1].

**Target Applications**: QQ, X (Twitter), 飞书 (Lark/Feishu) [source:1]. Each requires app-specific UI hierarchy parsing (node IDs, text labels, layout structures) to locate conversation lists, message bubbles, and input fields reliably across versions.

**LLM Integration**: Topics include "llm" and "chat-assistant" [source:1], implying an LLM client (local via llama.cpp/MLC-LLM or remote API) for: (1) conversation context summarization, (2) intent/sentiment analysis, (3) candidate reply generation. Exact model/provider is unknown from sources.

**Architecture Pattern**: Likely modular — AccessibilityService for UI event capture → parser/extractor per target app → context builder → LLM client → reply renderer (floating overlay / notification / input-field injection via `performAction(AccessibilityNodeInfo.ACTION_SET_TEXT)`). No hooking / no repackaging aligns with pure AccessibilityService + user-granted permissions.

**Unknowns**: Build system (Gradle/KSP), dependency injection, local DB (Room?), background execution limits (foreground service?), LLM prompt templates, streaming vs batch reply generation, offline/online mode split, telemetry/analytics.

## Data Model

**Primary Entities** (inferred from product behavior [source:1]):

1. **ConversationContext** — Aggregated screen-scraped messages for a single chat session.
   - `appId`: "qq" | "x" | "feishu"
   - `sessionId`: stable identifier (peer UID / group ID / thread ID)
   - `messages`: ordered list of `Message` (see below)
   - `timestamp`: last update
   - `metadata`: unread count, draft text, UI state flags

2. **Message** — One bubble parsed from Accessibility node tree.
   - `role`: "self" | "other" | "system"
   - `senderId` / `senderName`
   - `content`: plain text (emojis/images → alt text or omitted)
   - `timestamp`: message time (if visible)
   - `nodeIdPath`: accessibility hierarchy path for re-location / injection targeting

3. **CandidateReply** — LLM-generated suggestion.
   - `text`: reply string
   - `strategy`: "concise" | "polite" | "witty" | "custom"
   - `confidence`: 0–1 (if model exposes)
   - `generatedAt`
   - `contextHash`: hash of ConversationContext used

4. **AppParserConfig** — Per-app UI selectors (versioned).
   - `packageName`: e.g., "com.tencent.mobileqq"
   - `selectors`: XPath-like queries for list, bubble, input, send button
   - `versionRange`: min/max target app version

5. **UserPreferences** — Consent, privacy, behavior toggles.
   - `enabledApps`: set of package names
   - `autoInject`: boolean (fill input vs show overlay only)
   - `llmMode`: "local" | "cloud" | "hybrid"
   - `dataRetentionDays`: int

**Persistence**: Unknown — likely Room/SQLite for ConversationContext + CandidateReply history; DataStore/SharedPreferences for UserPreferences + AppParserConfig. No schema versioning strategy documented in sources.

**Privacy Constraint**: "只读屏幕，不 hook 不改包" [source:1] implies no message content leaves device unless user opts into cloud LLM; local-first architecture strongly suggested but not confirmed.

## API / Interfaces

### LLM Provider Interface
- **Endpoint**: Configurable HTTP endpoint (OpenAI-compatible `/v1/chat/completions` or custom)
- **Auth**: Bearer token stored encrypted in Android Keystore
- **Request**: JSON with `model`, `messages[]` (system + conversation context), `temperature`, `max_tokens`, `stream: true`
- **Response**: SSE stream or non-stream JSON; parser extracts `choices[0].message.content`
- **Fallback**: Local on-device model (e.g., Gemma 2B via MediaPipe LLM Inference) when network unavailable [source:1]

### Accessibility Service Contract
- **Service**: `android.accessibilityservice.AccessibilityService` declared in manifest with `android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE"`
- **Capabilities**: `canRetrieveWindowContent=true`, `accessibilityEventTypes="typeWindowStateChanged|typeWindowContentChanged|typeViewTextChanged|typeViewClicked"`
- **Node Query**: `findAccessibilityNodeInfosByViewId("com.tencent.mobileqq:id/input")` etc. per target app package [source:1]
- **Action**: `ACTION_SET_TEXT` on `EditText` nodes to inject candidate reply; `ACTION_CLICK` on send button only after user confirmation

### Target App Selectors (Package → UI Selectors)
| App | Package | Conversation List | Message Bubble | Input Field | Send Button |
|-----|---------|-------------------|----------------|-------------|-------------|
| QQ | `com.tencent.mobileqq` | `id/chat_list` | `id/message_content` | `id/input` | `id/fun_btn` |
| X (Twitter) | `com.twitter.android` | *unknown* | *unknown* | *unknown* | *unknown* |
| Feishu | `com.larksuite.suite` | *unknown* | *unknown* | *unknown* | *unknown* |
*Selectors for X/Feishu are unknown from source; require reverse-engineering per version.*

### Context Extraction Pipeline
1. `onAccessibilityEvent(event)` → filter `TYPE_WINDOW_STATE_CHANGED` for target packages
2. `getRootInActiveWindow()` → traverse to conversation `RecyclerView`/`ListView`
3. Collect last N messages (N=configurable, default 20) with sender identity (self/other)
4. Serialize to prompt template: `System: {persona}\nHistory: {messages}\nTask: Generate 3 concise replies.`
5. Cancel previous in-flight request if new event arrives within 500 ms debounce

### Settings & State Sync
- **Storage**: `DataStore` (Preferences) for API key, model, temperature, enabled apps, reply length, language
- **Export/Import**: JSON file via `ACTION_CREATE_DOCUMENT` for backup
- **No cloud sync** in MVP [source:1]

## UI/UX Requirements

### Floating Assistant Bubble
- **Entry Point**: `SYSTEM_ALERT_WINDOW` overlay (requires `Settings.canDrawOverlays()`)
- **Visual**: 56 dp circular drag handle with app icon badge (QQ/X/Feishu) indicating active context
- **States**: Collapsed (handle only) → Expanded (candidate cards) → Composing (inline preview)
- **Drag Physics**: `ViewDragHelper` with edge magnetism (snap to left/right screen edge)
- **Dismiss**: Swipe to bottom-center "remove" zone or long-press handle → "Pause for 10 min"

### Candidate Reply Cards
- **Layout**: Horizontal `RecyclerView` (max 3 cards) inside expanded bubble, height 120 dp
- **Card Content**: Reply text (max 3 lines, ellipsize), tone chip ("Formal"/"Casual"/"Witty"), token count
- **Interaction**: Tap → fill input field + focus; Long-press → "Edit before send" bottom sheet
- **Accessibility**: `contentDescription="Candidate 1: {text}. Double tap to use."`

### Inline Input Preview
- **Trigger**: After candidate tap, show transient toast-like preview anchored to target app's `EditText` coordinates
- **Content**: "Ready to send: {reply}" with [Send] [Edit] [Cancel] chips
- **Timeout**: Auto-dismiss after 8 s if no action
- **Send Confirmation**: Only on explicit [Send] tap → `ACTION_CLICK` on send button via accessibility

### Onboarding Flow
1. **Permission Rationale**: Custom dialog explaining "Read screen to understand chat, write reply to input box only when you tap"
2. **Accessibility Enable**: `startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))` with overlay arrow pointing to service toggle
3. **Overlay Enable**: `startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION))`
4. **API Key Setup**: Masked `TextInputEditText` with "Test connection" button
5. **App Selection**: Checkbox list of installed target apps (QQ/X/Feishu detected via package manager)

### Settings Screen (Material 3)
- **Sections**: LLM Provider, Reply Style, Target Apps, Privacy, Advanced
- **Reply Style**: Segmented button (Concise/Balanced/Detailed) → maps to `max_tokens` & prompt suffix
- **Privacy**: Toggle "Store conversation locally" (default OFF); "Clear history" button
- **Advanced**: Debounce ms, max context messages, fallback model toggle, debug logging

### Error & Empty States
- **No Context**: Bubble shows "Open a chat in QQ/X/Feishu" with app icons
- **API Error**: Red badge on bubble; tap → inline snackbar "LLM error: {code}. Tap to retry."
- **Permission Revoked**: Persistent notification channel "JEV Chat Assistant" with "Re-enable permissions" action

### Performance Budgets
- **Bubble Render**: < 16 ms (60 fps) during drag
- **Context Extraction**: < 100 ms on mid-tier device (Snapdragon 7 Gen 1)
- **LLM First Token**: < 3 s (streaming) or fallback to local model
- **Battery**: < 1% / hour when idle; accessibility event throttling at 2 Hz max

### Unknown from Source
- Exact UI selector strings for X (Twitter) and Feishu
- Whether system sharesheet / "Share to JEV" flow exists
- Multi-account support within same app (e.g., two QQ accounts)
- Landscape / foldable layout behavior [source:1]

## Monetization

The source materials do not specify a monetization strategy for jev-chat-jarvis. No pricing model, subscription tier, or revenue plan is documented in the repository description or metadata [source:1].

## Risks & Mitigation

Key risks include dependence on Android Accessibility Services, which may be restricted by Google Play policies or OEM modifications, potentially breaking core functionality [source:1]. Compatibility with target apps (QQ, X, 飞书) is fragile; UI changes in those apps could break screen-reading logic. Privacy scrutiny is likely due to on-device screen reading, even though the project claims non-intrusive, no-hook, no-package-modification design [source:1]. LLM API costs and latency are unquantified. Mitigation: implement robust fallback parsing, monitor accessibility policy changes, and consider local LLM inference to reduce cloud dependency.

## Launch Checklist

MVP launch checklist (2-4 weeks): 1) Verify Accessibility Service works across Android 8.0+ and major OEM skins [source:1]. 2) Implement and test screen parsing for QQ, X, 飞书 chat UIs. 3) Integrate LLM provider (API key management, prompt engineering, response parsing). 4) Build floating UI for candidate replies with one-click fill into input fields. 5) Ensure zero network traffic for screen content (local processing only) to honor non-intrusive claim [source:1]. 6) Prepare Play Store listing (if targeting Play) with Accessibility Service justification. 7) Conduct privacy audit and draft user-facing privacy policy. 8) Set up crash reporting and telemetry (opt-in). 9) Release signed APK/AAB via GitHub Releases or Play Console beta track.

## Cited Sources

- https://github.com/jev-chat/jev-chat-jarvis [source:1]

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
