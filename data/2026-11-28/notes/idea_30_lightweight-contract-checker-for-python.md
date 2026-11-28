---
idea_id: 30
title: "Lightweight Contract Checker for Python"
summary: "A Python library and CLI that lets developers annotate functions with preconditions, postconditions, and invariants using standard decorators, then validates them at runtime and optionally via static analysis, bringing formal verification practices to mainstream codebases."
origin: research
status: new
viability_score: 65
viability_confidence: 50
viability_basis: llm
viability_rationale: "The gap is clear: verification is desired but inaccessible in mainstream languages. A decorator-based contract library (like icontract or deal) can be built in 3-4 weeks with runtime checking and basic static hints. Competition exists but is fragmented; integration with pytest and type checkers adds"
tags: ["verification", "python", "correctness", "programming languages", "vim", "fonts"]
related: []
date: 2026-11-28
---

## Idea

A Python library and CLI that lets developers annotate functions with preconditions, postconditions, and invariants using standard decorators, then validates them at runtime and optionally via static analysis, bringing formal verification practices to mainstream codebases.

### Problem

The article argues mainstream languages lack built-in formal verification, forcing developers to adopt niche languages for correctness guarantees [source:0]. Teams cannot rewrite in verified languages but need lightweight, incremental verification they can adopt today.

### Viability

- score: 65/100 (confidence 50%)
- market: 60
- competition: 70
- time to MVP: 70
- risk: 60
- rationale: The gap is clear: verification is desired but inaccessible in mainstream languages. A decorator-based contract library (like icontract or deal) can be built in 3-4 weeks with runtime checking and basic static hints. Competition exists but is fragmented; integration with pytest and type checkers adds

### Topics

verification, python, correctness, programming languages, vim, fonts
