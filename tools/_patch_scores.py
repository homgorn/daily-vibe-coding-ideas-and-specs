import pathlib

p = pathlib.Path("src/engine/publish/site.py")
t = p.read_text(encoding="utf-8")

old_meta = '''def _meta_line(meta: dict) -> str:
    parts = []
    if meta.get("date"):
        parts.append(str(meta["date"]))
    if meta.get("viability_score") is not None:
        parts.append(f"viability {meta['viability_score']}/100")
    if meta.get("status"):
        parts.append(f"status: {meta['status']}")
    tags = meta.get("tags") or []
    if tags:
        parts.append("tags: " + ", ".join(str(t) for t in tags))
    return " · ".join(parts)
'''

new_meta = '''def _meta_line(meta: dict) -> str:
    parts = []
    if meta.get("date"):
        parts.append(str(meta["date"]))
    # A score without a recorded basis was often the old hardcoded 50. Showing
    # it would repeat fabricated data on a public page (constitution §1).
    if str(meta.get("viability_basis") or "").strip() == "llm":
        parts.append(f"viability {meta['viability_score']}/100")
    else:
        parts.append("viability: not recorded")
    if meta.get("status"):
        parts.append(f"status: {meta['status']}")
    tags = meta.get("tags") or []
    if tags:
        parts.append("tags: " + ", ".join(str(t) for t in tags))
    return " · ".join(parts)
'''

assert old_meta in t
t = t.replace(old_meta, new_meta)

old_badge = '''        score = e["meta"].get("viability_score")
        badge = f'<span class="badge">{score}</span>' if score is not None else ""
'''
new_badge = '''        score = e["meta"].get("viability_score")
        grounded = str(e["meta"].get("viability_basis") or "").strip() == "llm"
        badge = (
            f'<span class="badge">{score}</span>'
            if grounded and score is not None
            else '<span class="badge muted">unscored</span>'
        )
'''
assert old_badge in t
t = t.replace(old_badge, new_badge)

p.write_text(t, encoding="utf-8")
print("site scoring display patched")
