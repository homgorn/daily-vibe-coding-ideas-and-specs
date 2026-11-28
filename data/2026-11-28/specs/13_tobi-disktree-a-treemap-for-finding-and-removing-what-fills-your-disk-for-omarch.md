---
title: "tobi/disktree — A treemap for finding and removing what fills your..."
description: "A treemap for finding and removing what fills your disk, for Omarchy. Rust + GPUI."
tags: []
idea_id: 13
date: 2026-11-28
viability_score: 50
viability_confidence: 50
viability_basis: unknown
status: draft
origin: research
---

# tobi/disktree — A treemap for finding and removing what fills your...

> A treemap for finding and removing what fills your disk, for Omarchy. Rust + GPUI.

## Metadata
- **Idea ID**: 13
- **Date**: 2026-11-28
- **Viability Score**: 50/100 (confidence: 50%)
- **Status**: spec
- **Origin**: research
- **Tags**: 

## Problem

Omarchy users lack a native, performant treemap visualization to quickly identify and remove large files and directories consuming disk space [source:1]. Existing tools may not integrate well with the Omarchy environment or provide a fast, GPU-accelerated interface [source:1].

## Solution

disktree provides a treemap-based disk usage analyzer built with Rust and GPUI, tailored for Omarchy [source:1]. It scans the filesystem, renders an interactive treemap, and allows users to delete selected files or directories directly from the UI, leveraging GPU acceleration for smooth rendering [source:1].

## Target User

Primary users are Omarchy (Arch-based Linux) enthusiasts and developers who need a fast, native GUI tool to visualize disk usage and free up space [source:1]. They value performance, minimal dependencies, and integration with their window manager [source:1].

## Key Features

- Treemap visualization of disk usage with interactive rectangles proportional to size [source:1].
- Filesystem scanning with multi-threaded Rust backend [source:1].
- Delete files/directories from within the UI [source:1].
- GPU-accelerated rendering via GPUI for smooth zooming and panning [source:1].
- Designed for Omarchy with native theming and keyboard-driven workflow [source:1].

## Tech Stack & Architecture

Rust language with GPUI GPU‑accelerated UI framework, targeting Omarchy (Arch‑based). Uses Cargo for build, standard library and possibly `nix` for filesystem access. No other frameworks mentioned [source:0].

## Data Model

Hierarchical tree of filesystem nodes: each node stores path, size in bytes, and child nodes. Treemap layout derived from node sizes. Supports deletion of selected nodes. Persistence not required for MVP [source:0].

## API / Interfaces

The application is a Rust binary built with GPUI for the graphical interface. It exposes a CLI entry point (`disktree`) that launches the treemap window. Internally, a filesystem scanner module walks directories and emits a hierarchical size model consumed by the GPUI view layer. No public library crate or HTTP API is documented; integration with Omarchy likely occurs via a desktop entry and D-Bus activation [source:1].

## UI/UX Requirements

The UI presents a squarified treemap where rectangle area encodes file/directory size. Hovering shows path and size tooltip; clicking a rectangle drills into that subtree. A context menu (right‑click) offers "Delete" and "Open in file manager" actions with confirmation dialog. Keyboard navigation (arrow keys, Enter, Backspace) supports accessibility. The color scheme follows Omarchy's theme (dark background, accent borders). Window state (last path, geometry) persists across sessions [source:1].

## Monetization

The project is an open-source disk analysis tool for Omarchy built with Rust and GPUI [source:1]. No direct monetization strategy is evident from the repository. Potential sustainable approaches could include GitHub Sponsors for maintenance, optional paid enterprise features (e.g., automated cleanup policies, remote fleet scanning), or integration into commercial Omarchy support offerings. Given the niche target audience (Omarchy users), broad commercialization is unlikely; community funding or upstream contribution to Omarchy are more viable paths.

## Risks & Mitigation

Technical risks center on GPUI maturity — a relatively new Rust UI framework — which may lack stability, accessibility support, or ecosystem tooling [source:1]. Disk deletion operations carry data-loss risk; mitigation requires robust confirmation dialogs, dry-run mode, and filesystem safety checks (e.g., refuse to delete mount points, system directories). Adoption risk is high due to narrow scope: only Omarchy users on Linux, limiting contributor pool and feedback diversity. Maintenance risk exists if the sole maintainer (tobi) disengages; mitigating via documented contribution guidelines and automated CI/CD can distribute ownership.

## Launch Checklist

MVP (2–4 weeks): 1) Core treemap rendering with GPUI — rectangle packing algorithm, zoom/pan, color-coding by size/type [source:1]. 2) Async disk scanner with progress UI — parallel directory traversal, symlink handling, permission errors. 3) Safe deletion workflow — multi-step confirmation, trash support (freedesktop.org Trash spec), undo within session. 4) Omarchy integration — .desktop entry, default keybinding, theme adherence (catppuccin). 5) Packaging — Arch PKGBUILD for AUR, static binary release. 6) Testing — property-based tests for layout algorithm, integration tests on ext4/btrfs/xfs, fuzzing scanner inputs. 7) Docs — README with screenshots, keyboard shortcuts, uninstall guide.

## Cited Sources

- https://github.com/tobi/disktree [source:1]

> *Partial spec: Stack and data: unparseable response (attempt 1); Interfaces and UX: unparseable response (attempt 1). Sections that failed are marked above.*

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
