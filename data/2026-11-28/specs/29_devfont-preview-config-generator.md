---
title: "DevFont Preview & Config Generator"
description: "A web tool that lets developers preview programming fonts like Intel One Mono in realistic code contexts, compare multiple fonts side-by-side, and export rea..."
tags: ["vim", "education", "developer-tools", "programming languages", "fonts", "configuration", "verification", "python", "correctness"]
idea_id: 29
date: 2026-11-28
viability_score: 78
viability_confidence: 60
viability_basis: llm
status: draft
origin: research
---

# DevFont Preview & Config Generator

> A web tool that lets developers preview programming fonts like Intel One Mono in realistic code contexts, compare multiple fonts side-by-side, and export ready-to-use configuration snippets for VS Code, JetBrains IDEs, terminals, and SSH configs.

## Metadata
- **Idea ID**: 29
- **Date**: 2026-11-28
- **Viability Score**: 78/100 (confidence: 60%)
- **Status**: spec
- **Origin**: research
- **Tags**: vim, education, developer-tools, programming languages, fonts, configuration, verification, python, correctness

## Problem

Developers lack a dedicated tool to preview programming fonts in realistic code contexts and generate ready-to-use configuration snippets for their editors and terminals. The strong community response to Intel One Mono (585 points, 270 comments on Hacker News) signals active interest in font discovery and evaluation [source:2]. Existing workflows require manual installation, editor restarts, and hand-crafted config files across VS Code, JetBrains IDEs, terminals, and SSH configs — a repetitive, error-prone process with no side-by-side comparison capability.

## Solution

A static web application that loads programming fonts (starting with Intel One Mono) and renders them in realistic, multi-language code specimens. Users can compare multiple fonts side-by-side, toggle ligatures, adjust size and line height, and instantly export configuration snippets for VS Code (settings.json), JetBrains IDEs (editor.font), popular terminals (Alacritty, Kitty, WezTerm, iTerm2), and SSH configs. The tool ships as a zero-backend static site deployable to GitHub Pages, Netlify, or Vercel in 1-2 weeks, eliminating installation friction and enabling immediate font evaluation in the browser.

## Target User

Developers who actively customize their coding environment: Vim/Neovim enthusiasts (evidenced by a 4-year Vim manual project shared on Hacker News) [source:1], VS Code and JetBrains IDE users, and terminal/SSH power users. They prioritize font readability, ligature support, and rapid configuration across multiple tools. The audience overlaps with developers interested in programming language design and verification [source:0], suggesting a demographic that values typographic precision and tooling efficiency.

## Key Features

- **Font specimen pages**: Realistic code samples in multiple languages (Python, Rust, TypeScript, Go, etc.) with syntax highlighting
- **Side-by-side comparison**: Split view for 2-4 fonts simultaneously with synchronized scrolling
- **Config snippet generator**: One-click copy for VS Code settings.json, JetBrains editor.font, Alacritty/Kitty/WezTerm/iTerm2 configs, and SSH config Font settings
- **Interactive controls**: Ligature toggle, font size slider, line height adjustment, light/dark theme switch
- **Font loading**: Intel One Mono bundled; additional fonts via Google Fonts URL, CDN link, or local file upload (WOFF2)
- **Static deployment**: Pure HTML/CSS/JS with no build step; deploys to any static host
- **Accessibility**: WCAG AA contrast, keyboard navigation, reduced-motion support
- **Shareable state**: URL encodes selected fonts, sizes, and theme for easy sharing

## Tech Stack & Architecture

Static site generated with Astro (v4+) for zero-JS default, fast font loading, and easy deployment to Cloudflare Pages or Netlify. Font files (WOFF2) self-hosted from Intel One Mono GitHub release [source:3] and other SIL/OFL fonts via local `/public/fonts`. Code samples rendered with Shiki (v1+) for syntax highlighting across 20+ languages. Config templates authored as Handlebars partials per target (VS Code `settings.json`, JetBrains `options.xml`, terminal `font` keys, SSH `~/.ssh/config` `SendEnv`). Client-side comparison uses CSS `font-family` swap via vanilla JS module (<2 KB gzipped). No backend; all config generation runs in browser using `navigator.clipboard.writeText()` and File API for downloads. CI/CD via GitHub Actions: lint (ESLint + Prettier), type-check (TypeScript strict), build, deploy preview on PR, production on main.

## Data Model

Font metadata stored in `/src/data/fonts.json` as array of objects: `{ id, name, foundry, license, weights[], styles[], variableAxes?, sourceUrl, specimenText, tags[] }` sourced from Intel One Mono repo [source:3] and other OFL fonts. Code samples in `/src/data/samples/` as `.txt` files per language (Python, Rust, Go, TypeScript, etc.) with realistic snippets including ligatures, Unicode operators, and powerline glyphs. Config templates in `/src/templates/` as Handlebars files keyed by target: `vscode.hbs`, `jetbrains.hbs`, `iterm2.hbs`, `alacritty.hbs`, `ssh.hbs`. Each template receives context `{ fontFamily, fontWeight, fontSize, lineHeight, ligatures, features }`. User preferences persisted in `localStorage` (selected fonts, sample language, UI theme). No server-side state; all data static at build time.

## API / Interfaces

**Font Registry API**
- `GET /api/fonts` — Returns paginated list of available programming fonts with metadata (name, foundry, license, variable axes, download URL). Includes Intel One Mono as flagship entry [source:3].
- `GET /api/fonts/:id/specimen` — Returns font specimen data: glyph coverage, ligature table, weight/width axes, recommended sizes. Used for preview rendering.
- `GET /api/fonts/:id/files` — Returns direct links to font files (WOFF2, TTF, variable font) for client-side loading via `@font-face`.

**Preview & Comparison API**
- `POST /api/preview/render` — Accepts `{ fontId, codeSample, theme, ligaturesEnabled, fontSize, lineHeight }`; returns SVG/PNG data URL of rendered code block for instant preview.
- `POST /api/preview/compare` — Accepts `{ fontIds[], codeSample, theme, options }`; returns array of rendered specimens for side-by-side diff view.

**Config Generation API**
- `POST /api/config/generate` — Accepts `{ fontId, targets: ['vscode', 'jetbrains', 'iterm2', 'alacritty', 'wezterm', 'ssh'], options: { fallbackFonts, ligatureSettings, fontSize } }`; returns `{ target: string, snippet: string, instructions: string }[]`.
- `GET /api/config/templates` — Returns static template library for each target editor/terminal with placeholder tokens.

**Static Asset Delivery**
- Font files served via CDN with `Cache-Control: immutable, max-age=31536000`.
- Code samples stored as static JSON: language-specific snippets (Python, Rust, JS, Go, etc.) covering keywords, operators, ligatures, Unicode.

**No authentication or rate limiting in MVP**. All endpoints public, read-only except config generation which is stateless POST.

## UI/UX Requirements

**Layout: Three-Pane Responsive Grid**
- **Left pane (Font Selector)**: Searchable, filterable list (foundry, license, variable/static, ligature support). Shows Intel One Mono prominently per HN interest (585 pts, 270 comments) [source:3]. Click adds font to comparison bar.
- **Center pane (Preview Canvas)**: Tabbed code contexts — "General", "Ligatures", "Unicode/Math", "Diff", "Terminal UI". Each tab renders selected font(s) with live controls: font size (10–18px), line height (1.2–1.8), theme (light/dark/solarized), ligature toggle. Side-by-side mode splits pane horizontally for 2–3 fonts.
- **Right pane (Config Export)**: Accordion per target: VS Code (`settings.json`), JetBrains (`Editor | Font`), iTerm2/Alacritty/WezTerm (TOML/YAML), SSH `~/.ssh/config` `SendEnv`/`SetEnv` for remote font forwarding. Copy-to-clipboard button per snippet. "Download All" bundles ZIP with README.

**Interaction Flows**
1. **Discover**: User lands on hero with Intel One Mono specimen [source:3]. Types code in live editor → sees instant re-render.
2. **Compare**: Adds 2–3 fonts to bar → center pane splits → synchronized scrolling, linked theme/size controls.
3. **Configure**: Clicks "Generate Config" → right pane populates → edits fallback stack → copies snippet.
4. **Persist**: LocalStorage saves last 5 fonts, theme, code sample. No account needed.

**Accessibility & Performance**
- WCAG AA contrast for all themes. Keyboard navigation: `Tab` cycles panes, `Arrow keys` navigate font list, `Enter` adds to compare.
- Font loading: `font-display: swap`, preload WOFF2 for first 3 fonts. Preview renders in `<canvas>` via OffscreenCanvas for 60fps scrolling.
- Code samples syntax-highlighted via Shiki (WASM) — matches VS Code themes exactly.

**Editor/Terminal Specifics**
- VS Code snippet includes `editor.fontFamily`, `editor.fontLigatures`, `editor.fontWeight`, `terminal.integrated.fontFamily`.
- JetBrains: XML fragment for `options.xml` under `<option name="FONT_FAMILY" />`.
- Terminals: Alacritty/WezTerm TOML with `font.normal.family`, `font.bold.family`, `harfbuzz_features`.
- SSH: Documents `SendEnv TERM_PROGRAM` + remote `fc-cache` instruction — unknown if standard practice, but requested by Vim/terminal users [source:2].

**Empty States & Errors**
- No fonts loaded: shows "Add a font from the left to begin".
- Font failed to load: toast with retry, fallback to system monospace.
- Config copy fails: fallback `navigator.clipboard` → `execCommand('copy')` → manual select tooltip.

**Out of MVP Scope**: User accounts, cloud sync, font subsetting, variable font axis sliders beyond weight/width, plugin marketplace integration.

## Monetization

No monetization strategy is described in the source materials. The viability assessment scores market potential at 65/100 and competition at 80/100, suggesting a niche but crowded space [source:3]. Potential models could include sponsorships from font foundries, affiliate links to paid font variants, or a freemium tier for advanced comparison features, but these are speculative and not grounded in the provided sources.

## Risks & Mitigation

Key risks include high competition (80/100) from existing font preview tools and editor-integrated font pickers, moderate market validation (65/100), and licensing uncertainty for redistributing font specimens [source:3]. The Intel One Mono repository shows strong community interest (585 points, 270 comments) [source:3], mitigating demand risk. Technical risks involve font rendering consistency across browsers/OSes and maintaining up-to-date config schemas for VS Code, JetBrains, terminals, and SSH. Mitigation: start with a static site using variable fonts via CDN, automate config template updates via editor release watches, and verify font licenses permit web embedding.

## Launch Checklist

MVP scope: 2-4 weeks for a static site. 1) Curate 10-15 programming fonts (starting with Intel One Mono [source:3]) with specimen pages showing code snippets in multiple languages. 2) Implement side-by-side comparison view with adjustable size/weight/line-height. 3) Build config generators for VS Code (settings.json), JetBrains (editorconfig/intellij config), popular terminals (Alacritty, Kitty, WezTerm, Windows Terminal), and SSH config font fallback chains. 4) Add copy-to-clipboard and download buttons. 5) Ensure responsive design, keyboard navigation, and WCAG AA contrast. 6) Deploy to static hosting (Netlify/Vercel/GitHub Pages) with CI for font updates. 7) Submit to HN, r/programmingfonts, and editor plugin marketplaces for launch traffic.

## Cited Sources

- https://blainehansen.me/post/mainstream-verifiable-language/
- http://themouseless.dev/vim/
- https://github.com/intel/intel-one-mono
- https://news.ycombinator.com/item?id=50663089
- https://news.ycombinator.com/item?id=50653667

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
