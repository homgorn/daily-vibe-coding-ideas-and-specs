---
idea_id: 20
title: "MCP Router: Universal Agent Gateway"
summary: "Middleware that routes agent requests through MCP servers with automatic fallback when a server lacks a capability (e.g., Gmail MCP cannot send email)."
origin: research
status: new
viability_score: 66
viability_confidence: 40
viability_basis: llm
viability_rationale: "Single source identifies a concrete MCP limitation; building a router is technically straightforward. Confidence low because the article is a summary, not a spec, and MCP adoption trajectory is unclear."
tags: ["mcp", "agent-infrastructure", "api-gateway", "ai agents", "misalignment"]
related: []
date: 2026-11-28
---

## Idea

Middleware that routes agent requests through MCP servers with automatic fallback when a server lacks a capability (e.g., Gmail MCP cannot send email).

### Problem

Google is forcing agents onto MCP servers but the Gmail MCP cannot send email [source:2], revealing a fragmentation problem: agents break when a required MCP capability is missing.

### Viability

- score: 66/100 (confidence 40%)
- market: 55
- competition: 80
- time to MVP: 70
- risk: 60
- rationale: Single source identifies a concrete MCP limitation; building a router is technically straightforward. Confidence low because the article is a summary, not a spec, and MCP adoption trajectory is unclear.

### Topics

mcp, agent-infrastructure, api-gateway, ai agents, misalignment
