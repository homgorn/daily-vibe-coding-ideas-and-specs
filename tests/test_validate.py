"""Tests for validate module: 5 agents + SEO/GEO + legal."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from engine.validate import (
    parse_frontmatter,
    extract_urls,
    check_data_agent,
    check_text_agent,
    check_seo_geo,
    check_legal,
    check_post_agent,
    check_image_agent,
    check_video_agent,
    check_viability,
    validate_artifact,
)


GOOD_FRONTMATTER = """---
title: "AI Agent Framework Comparison 2026"
tags: [ai-agents, mcp, comparison]
origin: research
viability_score: 78
description: "A detailed comparison of the top AI agent frameworks in 2026, covering features, pricing, and best use cases for developers."
canonical: https://example.com/ai-agents
---

# AI Agent Framework Comparison 2026

## Problem
Developers need to choose between dozens of AI agent frameworks.

## FAQ
**Q: What is the best AI agent framework?**
A: It depends on your use case.

## Cited Sources
[1] Anthropic Docs — https://docs.anthropic.com — 2026-08-13
"""

BAD_CONTENT = """Some random text without frontmatter.
TODO: fix this.
"""


def test_parse_frontmatter():
    fm, body = parse_frontmatter(GOOD_FRONTMATTER)
    assert fm["title"].strip('"') == "AI Agent Framework Comparison 2026"
    assert fm["viability_score"] == 78
    assert isinstance(fm["tags"], list)
    assert "AI Agent Framework" in body


def test_parse_frontmatter_none():
    fm, body = parse_frontmatter("Just plain text")
    assert fm == {}
    assert body == "Just plain text"


def test_extract_urls():
    text = "See https://example.com/page and https://other.org/x."
    urls = extract_urls(text)
    assert "https://example.com/page" in urls
    assert any("https://other.org/x" in u for u in urls)


def test_data_agent_pass():
    fm, _ = parse_frontmatter(GOOD_FRONTMATTER)
    result = check_data_agent(GOOD_FRONTMATTER, fm)
    assert result.passed
    assert result.errors == []


def test_text_agent_pass():
    fm, _ = parse_frontmatter(GOOD_FRONTMATTER)
    result = check_text_agent(GOOD_FRONTMATTER, fm)
    assert result.passed
    assert result.errors == []


def test_text_agent_missing_frontmatter():
    result = check_text_agent(BAD_CONTENT, {})
    assert not result.passed
    assert any("frontmatter" in e.lower() or "Missing" in e for e in result.errors)


def test_seo_geo_pass():
    fm, _ = parse_frontmatter(GOOD_FRONTMATTER)
    result = check_seo_geo(GOOD_FRONTMATTER, fm)
    assert result.passed
    # Should have warnings for missing og_image but no errors
    assert result.errors == []


def test_seo_geo_multiple_h1():
    content = GOOD_FRONTMATTER + "\n# Another H1\n# Third H1\n"
    fm, _ = parse_frontmatter(content)
    result = check_seo_geo(content, fm)
    assert not result.passed
    assert any("H1" in e for e in result.errors)


def test_seo_geo_title_too_long():
    fm = {"title": "A" * 70, "description": "B" * 140}
    result = check_seo_geo("x" * 500, fm)
    # Title too long is a warning, not error
    assert any("too long" in w.lower() for w in result.warnings)


def test_legal_investment_no_disclaimer():
    content = "This investment opportunity promises revenue projection of 100%."
    result = check_legal(content, {})
    assert not result.passed
    assert any("disclaimer" in e.lower() for e in result.errors)


def test_legal_investment_with_disclaimer():
    content = "This investment opportunity. Not financial advice. DYOR."
    result = check_legal(content, {})
    assert result.passed


def test_image_agent_no_images():
    fm, _ = parse_frontmatter(GOOD_FRONTMATTER)
    result = check_image_agent(GOOD_FRONTMATTER, fm)
    assert result.passed
    assert any("og_image" in w for w in result.warnings)


def test_video_agent_normal_content():
    result = check_video_agent(BAD_CONTENT, {})
    assert result.passed


def test_post_agent():
    result = check_post_agent("x" * 100, {"description": "A" * 140})
    assert result.passed

def test_parse_frontmatter_quoted_value():
    fm, _ = parse_frontmatter('---\ntitle: "Hello World"\n---\nBody')
    assert fm["title"].strip('"') == "Hello World"


def test_validate_artifact_nonexistent():
    report = validate_artifact("/nonexistent/file.md")
    assert not report.passed
    assert any(r.agent == "structure" for r in report.results)


def test_validate_artifact_good(tmp_path):
    md = tmp_path / "test.md"
    md.write_text(GOOD_FRONTMATTER, encoding="utf-8")
    report = validate_artifact(md, "idea", check_links_online=False)
    assert report.passed
    assert len(report.results) == 9  # data + viability + text + image + video + post + seo_geo + links + legal


SCORED_FRONTMATTER = """---
title: "Spec With Grounded Viability"
description: "A spec whose viability was assessed by the model against its source materials."
tags: [agents, llm]
origin: research
viability_score: 72
viability_confidence: 55
viability_basis: llm
date: 2026-10-05
---

# Spec With Grounded Viability

## Problem
Something real. [source:0]

## FAQ
**Q?**
A.

## Cited Sources
[source:0] https://github.com/x/y
"""


UNSCORED_FRONTMATTER = SCORED_FRONTMATTER.replace(
    "viability_score: 72", "viability_score: 0"
).replace("viability_basis: llm", "viability_basis: none")


def test_unscored_idea_fails_the_gate(tmp_path):
    """ADR-010: an idea the model never scored must not publish.

    Viability used to be a hardcoded 50 on every idea — invented data shaped
    like an assessment, which constitution §1 forbids.
    """
    md = tmp_path / "unscored.md"
    md.write_text(UNSCORED_FRONTMATTER, encoding="utf-8")
    report = validate_artifact(md, "idea", check_links_online=False)
    assert not report.passed
    gate = next(r for r in report.results if r.agent == "viability")
    assert not gate.passed
    assert any("never assessed" in e for e in gate.errors)


def test_scored_idea_passes_the_gate(tmp_path):
    md = tmp_path / "scored.md"
    md.write_text(SCORED_FRONTMATTER, encoding="utf-8")
    report = validate_artifact(md, "idea", check_links_online=False)
    assert report.passed
    gate = next(r for r in report.results if r.agent == "viability")
    assert gate.passed


def test_literal_newline_in_heading_is_an_error():
    """A copied escape sequence makes the markdown heading inert.

    The generator's prompt showed an example shape containing `\\n\\n`, and the
    model reproduced it as text: data/2026-09-28/specs/10_f-droid-2-0.md
    rendered `## Problem\\n\\nF-Droid's current...` as a heading plus a run-on
    sentence.
    """
    content = SCORED_FRONTMATTER.replace(
        "## Problem\nSomething real. [source:0]",
        "## Problem\\n\\nSomething real. [source:0]",
    )
    fm, _ = parse_frontmatter(content)
    result = check_text_agent(content, fm)
    assert not result.passed
    assert any("Literal" in e for e in result.errors)


def test_missing_local_image_blocks(tmp_path):
    fm, _ = parse_frontmatter(SCORED_FRONTMATTER)
    result = check_image_agent("![x](assets/nope.png)", fm, root=tmp_path)
    assert not result.passed
    assert any("does not exist" in e for e in result.errors)


def test_declared_but_empty_og_image_blocks():
    fm = {"og_image": "", "title": "t"}
    result = check_image_agent("no images here", fm)
    assert not result.passed


def test_post_agent_uses_declared_platform_limit():
    fm = {"platform": "twitter", "description": "d" * 140}
    assert check_post_agent("x" * 100, fm, artifact_type="post").passed
    over = check_post_agent("x" * 400, fm, artifact_type="post")
    assert not over.passed
    assert any("twitter" in e for e in over.errors)


def test_post_agent_ignores_platform_word_in_body():
    """The old check warned on >280 chars if the body mentioned twitter.

    That was a warning about the wrong thing, on the wrong artifact kind.
    """
    body = "twitter is a platform " * 30
    result = check_post_agent(body, {"description": "d" * 140}, artifact_type="idea")
    assert result.passed
    assert result.errors == []


def test_video_agent_blocks_video_artifact_without_reference():
    result = check_video_agent("no links", {}, artifact_type="video")
    assert not result.passed
    ok = check_video_agent("see https://youtube.com/watch?v=x", {}, artifact_type="video")
    assert ok.passed


def test_validation_result_has_no_score_field():
    """ADR-012: score was computed from the warning count and read by nobody."""
    result = check_data_agent(SCORED_FRONTMATTER, {})
    assert not hasattr(result, "score")


def test_warnings_do_not_block_publication():
    fm, _ = parse_frontmatter(SCORED_FRONTMATTER)
    legal = check_legal("plain content", fm)
    assert legal.warnings
    assert legal.passed


def test_tbd_is_a_data_error():
    fm, _ = parse_frontmatter(SCORED_FRONTMATTER)
    result = check_data_agent("The price is TBD.", fm)
    assert not result.passed
    assert any("placeholder" in e for e in result.errors)

def test_legal_does_not_block_negated_investment_phrase():
    """'Revenue projections are unknown' is evidence of restraint, not a pitch."""
    content = "Specific pricing is unknown. Revenue projections are not supported by the sources."
    assert check_legal(content, {}).passed


def test_legal_still_blocks_a_real_investment_claim():
    content = "This investment opportunity offers expected returns of 20% per year."
    result = check_legal(content, {})
    assert not result.passed
    assert any("disclaimer" in e for e in result.errors)
