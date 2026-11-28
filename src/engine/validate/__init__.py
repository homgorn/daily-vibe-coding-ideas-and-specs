"""Validation: 9 agents, publication gated on every one being green.

constitution.md §3 (ADR-012): five core agents (data, text, image, video, post)
plus seo_geo, links, legal and generation.

Two rules make this layer real rather than decorative:

- An agent that can never emit an `error` cannot block anything. `image`, `post`
  and `video` previously had no path to `errors`, so four of nine agents were
  theatre. Each now has a real failure condition.
- `warnings` never block. Mixing a blocking check and an advisory note in one
  `passed` flag makes the gate unpredictable. `score` was computed from the
  warning count and read by nobody; it is gone.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from engine.spec import FALLBACK_MARKER as SPEC_FALLBACK_MARKER

ROOT = Path(__file__).resolve().parents[3]

TRUSTED_DOMAINS = {
    "wikipedia.org", "en.wikipedia.org", "ru.wikipedia.org",
    "arxiv.org", "mdn.io", "developer.mozilla.org",
    "w3.org", "www.w3.org", "specs.w3.org",
    "github.com", "docs.github.com", "api.github.com",
    "openai.com", "docs.openai.com", "platform.openai.com",
    "anthropic.com", "docs.anthropic.com",
    "vercel.com", "nextjs.org", "docs.python.org",
    "docs.rs", "crates.io", "npmjs.com", "npmjs.org",
    "stackoverflow.com", "news.ycombinator.com",
    "gov", "edu", "ieee.org", "acm.org",
    "cloudflare.com", "developers.cloudflare.com",
}

FRONTMATTER_REQUIRED = ["title", "tags", "origin", "viability_score"]

# Platform limits for the `post` agent. Previously it warned when the word
# "twitter" appeared anywhere in a >280-char artifact, which is not a check.
PLATFORM_LIMITS = {"twitter": 280, "x": 280, "linkedin": 3000, "bluesky": 300}

INVESTMENT_KEYWORDS = [
    "investment opportunity",
    "investors should",
    "revenue projection",
    "expected returns",
    "fundraising round",
]


@dataclass
class ValidationResult:
    agent: str
    passed: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ValidationReport:
    artifact_path: str
    artifact_type: str
    results: list[ValidationResult] = field(default_factory=list)
    passed: bool = False

    @property
    def all_passed(self) -> bool:
        return all(r.passed for r in self.results)

    @property
    def summary(self) -> dict:
        return {
            "artifact": self.artifact_path,
            "type": self.artifact_type,
            "passed": self.all_passed,
            "agents": [
                {"agent": r.agent, "passed": r.passed,
                 "errors": r.errors, "warnings": r.warnings}
                for r in self.results
            ],
        }


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """Parse YAML-like frontmatter from markdown."""
    if not content.startswith("---"):
        return {}, content
    try:
        end = content.index("---", 3)
        fm_text = content[3:end].strip()
        body = content[end + 3:].strip()
    except ValueError:
        return {}, content

    fm = {}
    for line in fm_text.splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        if value.startswith("[") and value.endswith("]"):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                value = [v.strip().strip("'\"") for v in value[1:-1].split(",") if v.strip()]
        elif value in ("true", "false"):
            value = value == "true"
        elif value.isdigit():
            value = int(value)
        fm[key] = value
    return fm, body


def extract_urls(text: str) -> list[str]:
    """Extract all URLs from text."""
    url_pattern = re.compile(r"https?://[^\s\)\]\>\"\'\,\;\)]+")
    urls = url_pattern.findall(text)
    return list(set(u.rstrip(".,;:!?") for u in urls))


def check_data_agent(content: str, fm: dict) -> ValidationResult:
    """Data agent: factual claims carry citations; no invented data."""
    errors: list[str] = []
    warnings: list[str] = []

    has_citation = bool(
        re.search(r"Cited:|## Cited Sources|\[source:\d+\]|\[\d+\]", content, re.IGNORECASE)
    )
    if not has_citation:
        warnings.append("No citation block found (Cited: or ## Cited Sources)")

    if "viability_score" in fm:
        score = fm["viability_score"]
        if isinstance(score, (int, float)) and not (0 <= score <= 100):
            errors.append(f"viability_score out of range 0-100: {score}")

    fabricated = re.search(r"\bTBD\b|\bto be determined\b", content)
    if fabricated:
        errors.append("Artifact contains an unresolved placeholder (TBD)")

    return ValidationResult("data", not errors, errors, warnings)


def check_viability(fm: dict, artifact_type: str) -> ValidationResult:
    """Viability gate: an unscored idea must never publish.

    ADR-010. Viability used to be the literal 50 for every idea — invented data
    presented as an assessment, which constitution §1 forbids. Synthesis now
    records `viability_basis`; `none` means the model returned nothing and the
    artifact stays unpublished instead of carrying a fabricated number.
    """
    errors: list[str] = []
    warnings: list[str] = []
    if artifact_type not in ("idea", "spec"):
        return ValidationResult("viability", True, errors, warnings)

    basis = str(fm.get("viability_basis", "")).strip()
    score = fm.get("viability_score")

    if basis == "none":
        errors.append(
            "Viability was never assessed (viability_basis: none) — "
            "regenerate before publishing. constitution.md §1 forbids "
            "publishing an unsourced number."
        )
        return ValidationResult("viability", False, errors, warnings)

    if not basis:
        warnings.append(
            "viability_basis missing — artifact predates ADR-010 and its score "
            "has no recorded provenance"
        )
    if isinstance(score, int) and score == 0:
        errors.append("viability_score is 0 with no basis marker — cannot tell a real 0 from a placeholder")
    return ValidationResult("viability", not errors, errors, warnings)


def check_text_agent(content: str, fm: dict) -> ValidationResult:
    """Text agent: structure, frontmatter, readability."""
    errors: list[str] = []
    warnings: list[str] = []

    for req in FRONTMATTER_REQUIRED:
        if req not in fm:
            errors.append(f"Missing required frontmatter field: {req}")

    title = fm.get("title", "")
    if title and len(title) > 70:
        warnings.append(f"Title too long: {len(title)} chars (max 70)")
    if len(content) < 200:
        warnings.append(f"Content too short: {len(content)} chars")

    h1_count = len(re.findall(r"^# ", content, re.MULTILINE))
    if h1_count > 1:
        warnings.append(f"Multiple H1 headings: {h1_count}")
    if h1_count == 0 and not content.startswith("#"):
        warnings.append("No H1 heading found")

    headings = re.findall(r"^(#{1,6}) ", content, re.MULTILINE)
    prev_level = 0
    for h in headings:
        level = len(h)
        if level > prev_level + 1 and prev_level > 0:
            warnings.append(f"Skipped heading level: H{prev_level} -> H{level}")
        prev_level = level

    for placeholder in ("TODO", "FIXME", "Lorem ipsum", "auto-generated fallback"):
        if placeholder.lower() in content.lower():
            warnings.append(f"Placeholder text found: {placeholder}")

    # A literal "\n" in the body means the generator copied an escape sequence
    # out of a prompt example instead of emitting a real newline: the markdown
    # heading is then inert. Seen in data/2026-09-28/specs/10_f-droid-2-0.md.
    if re.search(r"^##\s+\w[^\n]*\\n\\n", content, re.MULTILINE):
        errors.append(
            "Literal \\n in a heading — generator copied an escape sequence "
            "from the prompt example; regenerate"
        )

    return ValidationResult("text", not errors, errors, warnings)


def check_image_agent(content: str, fm: dict, root: Path | None = None) -> ValidationResult:
    """Image agent: referenced local assets must exist; declared og:image must be set."""
    errors: list[str] = []
    warnings: list[str] = []
    base = root or ROOT

    for img in re.findall(r"!\[.*?\]\((.*?)\)", content):
        if img.startswith(("http://", "https://", "data:")):
            continue
        if not (base / img).exists():
            errors.append(f"Referenced local image does not exist: {img}")

    if "og_image" in fm and not str(fm.get("og_image") or "").strip():
        errors.append("og_image declared but empty")
    elif "og_image" not in fm and "image" not in fm:
        warnings.append("No og_image/image in frontmatter")

    return ValidationResult("image", not errors, errors, warnings)


def check_video_agent(content: str, fm: dict, artifact_type: str = "idea") -> ValidationResult:
    """Video agent: a video artifact must actually reference a video."""
    errors: list[str] = []
    warnings: list[str] = []

    refs = re.findall(r"(youtube\.com|youtu\.be|vimeo\.com|tiktok\.com)", content)
    if artifact_type == "video" and not refs:
        errors.append("Video artifact with no video reference")
    elif artifact_type == "video":
        warnings.append(f"Video artifact references {len(refs)} link(s), not verified")

    return ValidationResult("video", not errors, errors, warnings)


def check_post_agent(content: str, fm: dict, artifact_type: str = "idea") -> ValidationResult:
    """Post agent: platform limits hold for the declared platform only."""
    errors: list[str] = []
    warnings: list[str] = []

    declared = str(fm.get("platform") or fm.get("type") or "").strip().lower()
    limits = {name: limit for name, limit in PLATFORM_LIMITS.items() if name in declared}
    if not limits and artifact_type == "post":
        limits = {"twitter": 280}

    for platform, limit in limits.items():
        if len(content) > limit:
            errors.append(f"{platform} artifact is {len(content)} chars, limit {limit}")

    desc = fm.get("description", "")
    if artifact_type == "post" and not str(desc).strip():
        errors.append("Post artifact has no description")

    return ValidationResult("post", not errors, errors, warnings)


def check_seo_geo(content: str, fm: dict) -> ValidationResult:
    """SEO/GEO checker: title, description, structure, schema."""
    errors: list[str] = []
    warnings: list[str] = []

    title = fm.get("title", "")
    desc = fm.get("description", "")

    if not title:
        errors.append("Missing title")
    elif len(title) > 60:
        warnings.append(f"Title too long: {len(title)} (max 60)")

    if not desc:
        warnings.append("Missing description (120-160 chars recommended)")
    elif not (120 <= len(desc) <= 160):
        warnings.append(f"Description length {len(desc)} (ideal 120-160)")

    if "keywords" not in fm and "tags" not in fm:
        warnings.append("No keywords/tags in frontmatter")
    if not fm.get("tags"):
        warnings.append(
            "tags is empty — spec tags come from item_tags, which synthesis "
            "now populates (ADR-010)"
        )
    if "canonical" not in fm:
        warnings.append(
            "No canonical in frontmatter — the site builder emits it in HTML at "
            "publish time (site.py); any non-HTML channel must set it itself"
        )

    if not re.search(r"## (FAQ|Q&A|Вопрос)", content, re.IGNORECASE):
        warnings.append("No FAQ block (recommended for GEO/AEO)")
    if '"@type"' not in content and "schema.org" not in content:
        warnings.append("No JSON-LD structured data (recommended)")

    h1_count = len(re.findall(r"^# ", content, re.MULTILINE))
    if h1_count > 1:
        errors.append(f"Multiple H1 headings: {h1_count} (SEO violation)")

    return ValidationResult("seo_geo", not errors, errors, warnings)


def check_links(content: str, fm: dict, timeout: int = 10, max_urls: int = 20) -> ValidationResult:
    """Link checker: external links must resolve. Errors, not warnings.

    constitution.md §1: a broken external link fails validation. This used to
    downgrade 403/405/429 to warnings, which is defensible for a rate limiter
    but not for a 404.
    """
    errors: list[str] = []
    warnings: list[str] = []

    urls = extract_urls(content)
    if not urls:
        warnings.append("No links found in content")
        return ValidationResult("links", True, errors, warnings)

    for url in sorted(urls)[:max_urls]:
        try:
            req = urllib.request.Request(url, method="HEAD")
            req.add_header("User-Agent", "DailyVibeEngine/0.1")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status >= 400:
                    errors.append(f"Broken link ({resp.status}): {url}")
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 405, 429):
                warnings.append(f"Unreachable ({exc.code}), may be bot blocking: {url}")
            else:
                errors.append(f"Broken link ({exc.code}): {url}")
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"Link check failed: {url} — {type(exc).__name__}")

    return ValidationResult("links", not errors, errors, warnings)


def check_legal(content: str, fm: dict) -> ValidationResult:
    """Legal check: disclaimers, copyright, AI disclosure."""
    errors: list[str] = []
    warnings: list[str] = []
    lowered = content.lower()

    # A sentence saying "revenue projections are unknown" is the opposite of
    # an investment claim. Matching the bare phrase blocked three otherwise
    # valid specs after the live run of 2026-11-28.
    negations = ("unknown", "not documented", "no pricing", "no price",
                 "lack", "without", "not supported", "cannot", "unavailable")
    actual_claim = False
    for keyword in INVESTMENT_KEYWORDS:
        for match in re.finditer(re.escape(keyword), lowered):
            window = lowered[max(0, match.start() - 110) : match.end() + 110]
            if any(word in window for word in negations):
                continue
            actual_claim = True
            break
        if actual_claim:
            break

    if actual_claim and not re.search(
        r"disclaimer|not financial advice|не является инвестиционной|DYOR",
        content,
        re.IGNORECASE,
    ):
        errors.append("Investment content requires a disclaimer")

    if "ai-generated" not in lowered and "generated by ai" not in lowered:
        warnings.append("Consider AI content disclosure (EU AI Act)")
    if "cc by-nc-nd" not in lowered and "license" not in lowered:
        warnings.append("No license notice found")
    if "bmad" in lowered and "™" not in content:
        warnings.append("BMAD referenced without trademark notice")

    return ValidationResult("legal", not errors, errors, warnings)


def validate_artifact(
    filepath: str | Path,
    artifact_type: str = "idea",
    check_links_online: bool = False,
    link_timeout: int = 10,
    root: Path | None = None,
) -> ValidationReport:
    """Run all validation agents on an artifact."""
    filepath = Path(filepath)
    if not filepath.exists():
        report = ValidationReport(str(filepath), artifact_type)
        report.results.append(ValidationResult(
            "structure", False, [f"File not found: {filepath}"], []
        ))
        report.passed = False
        return report

    content = filepath.read_text(encoding="utf-8")
    fm, _body = parse_frontmatter(content)

    report = ValidationReport(str(filepath), artifact_type)

    # Generation gate: an artifact the generator failed to fill in must never
    # pass. Template filler reads exactly like a real spec on the surface, so
    # without this check the pipeline happily publishes empty analysis.
    if SPEC_FALLBACK_MARKER in content:
        report.results.append(ValidationResult(
            "generation", False,
            [
                "Spec generation failed — body was never filled in "
                f"({SPEC_FALLBACK_MARKER}). Regenerate before publishing."
            ],
            [],
        ))

    report.results.append(check_data_agent(content, fm))
    report.results.append(check_viability(fm, artifact_type))
    report.results.append(check_text_agent(content, fm))
    report.results.append(check_image_agent(content, fm, root))
    report.results.append(check_video_agent(content, fm, artifact_type))
    report.results.append(check_post_agent(content, fm, artifact_type))
    report.results.append(check_seo_geo(content, fm))

    if check_links_online:
        report.results.append(check_links(content, fm, timeout=link_timeout))
    else:
        report.results.append(ValidationResult(
            "links", True, [], ["Offline mode — links not checked"]
        ))

    report.results.append(check_legal(content, fm))

    report.passed = report.all_passed
    return report


def validate_all(
    directory: str | Path,
    artifact_type: str = "idea",
    check_links_online: bool = False,
    link_timeout: int = 10,
) -> list[ValidationReport]:
    """Validate all markdown files in a directory."""
    reports = []
    for md_file in sorted(Path(directory).glob("*.md")):
        reports.append(
            validate_artifact(md_file, artifact_type, check_links_online, link_timeout)
        )
    return reports


def validate_config(config: dict, artifact_type: str = "idea") -> dict:
    """Read validation switches from config.yaml."""
    section = config.get("validate", {})
    return {
        "check_links_online": bool(section.get("link_check_online", False)),
        "link_timeout": int(section.get("link_check_timeout_s", 10)),
        "artifact_type": artifact_type,
        "require_all": bool(section.get("require_all", True)),
    }