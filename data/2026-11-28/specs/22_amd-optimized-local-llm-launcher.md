---
title: "AMD-Optimized Local LLM Launcher"
description: "A cross-platform desktop app that auto-detects AMD GPUs, downloads quantized models, and runs them via the AMD llama.cpp fork with one-click model switching..."
tags: ["local-llm", "amd-gpu", "desktop-app", "self-hosting", "local llm", "llama.cpp", "nextcloud", "productivity", "appliance"]
idea_id: 22
date: 2026-11-28
viability_score: 72
viability_confidence: 60
viability_basis: llm
status: draft
origin: research
---

# AMD-Optimized Local LLM Launcher

> A cross-platform desktop app that auto-detects AMD GPUs, downloads quantized models, and runs them via the AMD llama.cpp fork with one-click model switching and performance presets.

## Metadata
- **Idea ID**: 22
- **Date**: 2026-11-28
- **Viability Score**: 72/100 (confidence: 60%)
- **Status**: spec
- **Origin**: research
- **Tags**: local-llm, amd-gpu, desktop-app, self-hosting, local llm, llama.cpp, nextcloud, productivity, appliance

## Problem

AMD GPU owners face significant friction running local LLMs: the AMD-specific llama.cpp fork exists but requires manual compilation, model quantization selection, and runtime configuration [source:2]. Self-hosting interest is high (1095 HN points) but technical barriers prevent adoption [source:1]. No unified desktop experience auto-detects AMD hardware, fetches compatible GGUF models, and exposes performance presets — users must stitch together CLI tools, Python envs, and model hubs manually.

## Solution

A cross-platform desktop application that wraps the AMD llama.cpp fork, auto-detects ROCm/HIP-capable GPUs, provides a curated GGUF model browser with one-click download, and applies performance presets (latency vs throughput) per model. The app manages the llama.cpp server lifecycle, exposes a local OpenAI-compatible API, and persists model selections — delivering the "appliance" experience self-hosters want [source:1] without requiring Docker or CLI expertise [source:3].

## Target User

Privacy-conscious developers, researchers, and power users who own AMD GPUs (RDNA2/3, CDNA) and want local LLM inference without cloud dependency. They follow HN discussions on self-hosting [source:1] and AMD llama.cpp [source:2], understand GGUF quantization trade-offs, but lack time to maintain custom build pipelines. They prefer a native desktop app over web UIs or container orchestration [source:3].

## Key Features

1. **Hardware auto-detection**: Query ROCm/HIP runtime, enumerate AMD GPUs, validate compute capability.
2. **GGUF model hub integration**: Browse/search quantized models (Llama, Mistral, Qwen, etc.) with size/quant tags; one-click download with resume/verify.
3. **AMD llama.cpp runtime**: Bundle pre-built binaries for Windows/Linux/macOS; manage server process (start/stop/restart) with GPU offload flags.
4. **Performance presets**: Pre-configured `--ngl`, `--batch-size`, `--threads`, `--flash-attn` profiles per model size (7B/13B/30B/70B) for latency or throughput.
5. **Model switcher**: Hot-swap loaded model via API without restarting server; persist last-used model.
6. **Local OpenAI-compatible API**: Expose `/v1/chat/completions` on localhost for drop-in use with existing tools.
7. **Cross-platform installer**: Signed MSI/Deb/AppImage/dmg with auto-update; no admin rights for user-space operation.
8. **Resource monitor**: Real-time VRAM/RAM/GPU utilization overlay; thermal throttle warnings.

## Tech Stack & Architecture

**Core Runtime**: Electron (Chromium + Node.js) for cross-platform desktop delivery on Windows, macOS, Linux. Rationale: single codebase, native GPU detection APIs, mature auto-updater, and proven in local-LLM UIs (e.g., LM Studio, Jan). **GPU Detection & AMD Integration**: `node-gpu-detect` or `lspci`/`dxdiag` parsing via child_process for AMD vendor ID (0x1002) and ROCm/HIP runtime presence. The AMD-specific llama.cpp fork [source:1] provides HIPBLAS/ROCm backends; bundle prebuilt binaries per platform (Windows: hipblas.dll, Linux: libhipblas.so, macOS: Metal fallback). **Model Runtime**: Embed the AMD llama.cpp fork as a sidecar binary (`llama-server` + `llama-cli`) invoked via stdio or local HTTP (127.0.0.1:8080). Use GGUF quantization formats (Q4_K_M, Q5_K_M, Q8_0) from Hugging Face Hub. **Model Registry & Downloads**: Client-side index of curated AMD-optimized models (Llama-3.1-8B, Nemotron-3-8B, Qwen2.5-7B) stored in local SQLite; downloads via `axios` with resume support and SHA256 verification. **State & Settings**: `electron-store` (JSON on disk) for user preferences, performance presets ("Max Perf", "Balanced", "Power Save"), and model metadata. **UI Framework**: React + TypeScript + Tailwind CSS; `shadcn/ui` components for consistent, accessible controls. **IPC & Security**: Context-isolated preload script exposing only `invoke('gpu:detect')`, `invoke('model:download')`, `invoke('llama:start')` channels; CSP strict, no `nodeIntegration`. **Packaging & Distribution**: `electron-builder` with NSIS (Windows), DMG (macOS), AppImage/deb/rpm (Linux); code-signing certs for Windows/macOS (unknown if budget allows). **Telemetry (Opt-in)**: Anonymous crash reports via Sentry; no usage tracking without consent. **CI/CD**: GitHub Actions matrix builds on ubuntu-latest, windows-latest, macos-latest; artifact upload to GitHub Releases. **Unknowns**: Exact AMD llama.cpp fork repo URL, ROCm version compatibility matrix, HIPBLAS binary licensing for redistribution, whether Metal on Apple Silicon AMD eGPU is supported.

## Data Model

**Entities & Stores**

1. **GPUProfile** (in-memory, derived at startup)
   - `vendorId: string` — "0x1002" for AMD
   - `deviceId: string` — PCI device ID (e.g., "0x73BF" for RX 7900 XTX)
   - `name: string` — marketing name from PCI DB
   - `vramBytes: number` — detected VRAM
   - `rocVersion?: string` — ROCm/HIP runtime version if present
   - `hipblasPath?: string` — resolved path to bundled hipblas lib
   - `computeCapability: 'gfx1030' | 'gfx1100' | 'gfx1101' | 'unknown'` — maps to llama.cpp `-ngl` defaults

2. **ModelManifest** (local SQLite table `models`)
   - `id: string` — slug (e.g., "llama-3.1-8b-q4_k_m")
   - `displayName: string`
   - `repoId: string` — Hugging Face repo (e.g., "bartowski/Meta-Llama-3.1-8B-Instruct-GGUF")
   - `filename: string` — GGUF file in repo
   - `quantization: 'Q4_K_M' | 'Q5_K_M' | 'Q8_0' | string`
   - `sizeBytes: number`
   - `sha256: string`
   - `contextLength: number` — default 8192
   - `architecture: 'llama' | 'qwen' | 'nemotron' | string`
   - `amdOptimized: boolean` — true if tested on AMD fork
   - `downloadUrl: string` — resolved CDN URL
   - `installedAt?: number` — epoch ms
   - `lastUsedAt?: number`

3. **PerformancePreset** (JSON in `electron-store`)
   - `id: 'max_perf' | 'balanced' | 'power_save' | 'custom'`
   - `label: string`
   - `gpuLayers: number` — `-ngl` value (0 = CPU only)
   - `threads: number` — `-t` CPU threads
   - `batchSize: number` — `-b` prompt batch
   - `ubatchSize: number` — `-ub` micro-batch
   - `flashAttn: boolean` — `--flash-attn`
   - `splitMode: 'layer' | 'row' | 'none'` — tensor split
   - `envVars: Record<string,string>` — e.g., `HSA_OVERRIDE_GFX_VERSION`

4. **RuntimeConfig** (per-model override, stored in `electron-store`)
   - `modelId: string` (FK to ModelManifest)
   - `presetId: string` (FK to PerformancePreset)
   - `customArgs: string[]` — extra llama.cpp flags
   - `port: number` — server port (default 8080)
   - `autoStart: boolean`

5. **AppSettings** (singleton in `electron-store`)
   - `theme: 'system' | 'light' | 'dark'`
   - `language: string`
   - `telemetryOptIn: boolean`
   - `autoCheckUpdates: boolean`
   - `modelsDir: string` — user-configurable root
   - `logLevel: 'error' | 'warn' | 'info' | 'debug'`

**Relationships**: GPUProfile → (1:1) RuntimeConfig (active model). ModelManifest → (1:N) RuntimeConfig (per-model tuning). PerformancePreset → (1:N) RuntimeConfig.

**Persistence**: SQLite (`better-sqlite3`) for ModelManifest (indexable, migratable). `electron-store` (JSON) for key-value settings. Binary GGUF files on disk at `{modelsDir}/{id}/{filename}`.

**Unknowns**: Whether AMD fork requires per-model `hipblas` tuning params; exact schema for llama.cpp server API responses; migration strategy when fork updates break GGUF compat.

## API / Interfaces

The application will expose a local REST/gRPC interface for model management and inference, wrapping the AMD llama.cpp fork's CLI/server modes. Auto-detection of AMD GPUs will use platform-specific APIs (ROCm on Linux, DirectML on Windows, Metal on macOS) — exact interfaces unknown from sources. Model downloading will integrate with GGUF model hubs (e.g., Hugging Face) via HTTPS; authentication and rate-limiting handling unknown. One-click model switching implies a model registry API with versioning and quantization metadata. Performance presets will map to llama.cpp runtime flags (threads, context size, GPU layers) exposed as named profiles. No source details on IPC between UI and inference backend [source:2].

## UI/UX Requirements

Cross-platform desktop app (Windows, macOS, Linux) with native look-and-feel, inspired by self-hosting tooling trends [source:1] and Nextcloud's desktop app approach [source:3]. Main window: GPU status dashboard showing detected AMD device, VRAM, driver version. Model library view: searchable, filterable list of downloaded/available quantized models with size, quantization, and performance tags. One-click model switch: dropdown or sidebar to activate a model, triggering hot-swap of llama.cpp instance. Performance presets: "Balanced", "Speed", "Quality" radio buttons mapping to preset flag bundles; advanced toggle for manual flag editing. Settings: model download directory, Hugging Face token, backend selection (llama.cpp fork vs. upstream), log viewer. Onboarding: first-run GPU detection, recommended model download, benchmark run. Accessibility: keyboard navigation, screen reader labels. Dark/light theme. Unknown: exact widget toolkit (Electron, Tauri, Flutter, Qt) and design system [source:1][source:3].

## Monetization

Strong Hacker News engagement signals demand: 1,095 points for self-hosting AI content [source:1] and 438 points for the AMD-specific llama.cpp fork [source:2] indicate a motivated technical audience. However, the source materials do not quantify AMD GPU install base, willingness to pay, or pricing benchmarks for local LLM tooling. Monetization strategy remains unknown; potential paths include a free core with optional paid presets/plugins, enterprise support contracts, or donationware, but no data in sources validates any model.

## Risks & Mitigation

Technical risk: AMD ROCm/HIP driver fragmentation across Linux/Windows may break GPU detection or llama.cpp performance; mitigation requires CI matrix across GPU generations. Market risk: NVIDIA CUDA dominance limits addressable market; sources show AMD fork interest (438 pts) but not install base size [source:2]. Maintenance risk: upstream llama.cpp moves fast; fork divergence could increase merge burden. Competitive risk: existing tools (LM Studio, GPT4All) may add AMD support; differentiation via one-click presets and auto-detection is unproven. All risk assessments are inferred; sources provide no quantitative risk data.

## Launch Checklist

MVP scope (2-3 weeks per viability note): 1) Cross-platform desktop shell (Tauri/Electron) with AMD GPU detection via ROCm/OpenCL/Vulkan queries. 2) Bundled AMD llama.cpp fork binary (from [source:2] fork) with version pinning. 3) GGUF model catalog fetcher (Hugging Face API) with quantization filter. 4) One-click model install/switch UI with VRAM-aware preset selector (low/balanced/high). 5) Performance preset persistence and kernel launch param tuning. 6) Auto-updater for app and llama.cpp binary. 7) Opt-in crash/usage telemetry. 8) Signed installers for Windows/macOS/Linux (AppImage/Flatpak). 9) README with GPU compatibility matrix (unknown from sources). 10) Launch announcement targeting HN self-hosting community [source:1].

## Cited Sources

- https://janlukas.blog/posts/ai-self-hosting [source:1]
- https://devnull.land/amd-specific-llama-cpp [source:2]
- https://nextcloud.com/blog/euro-office-comes-to-your-desktop-with-the-nextcloud-office-desktop-app/ [source:3]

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
