import pathlib

p = pathlib.Path("src/engine/publish/site.py")
text = p.read_text(encoding="utf-8")

start = text.index("def _article(entry: dict, kind: str, rel: str, site: dict) -> str:")
end = text.index("def _filter_validated(", start)

replacement = '''def _article(entry: dict, kind: str, rel: str, site: dict) -> str:
    meta = entry["meta"]
    crumb_kind = "Ideas" if kind == "idea" else "Specs"
    crumb_href = "index.html"
    published = str(meta.get("date", ""))
    base = site["base_url"].rstrip("/")
    url = f"{base}/{entry['path']}"

    # Answer-first: the first 40-80 words after H1 must stand alone as a
    # quotable answer. Derived from artifact data, never invented.
    summary = re.sub(r"\\s+", " ", str(meta.get("description") or "")).strip()
    about = summary or f"A {kind} published by {site['title']}."
    answer = (
        f"{entry['title']} is a {kind} from {site['title']}. {about} "
        f"Published {published}. Source materials and validation results are "
        f"linked on this page."
    )

    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article" if kind == "idea" else "TechArticle",
        "headline": entry["title"],
        "description": answer[:300],
        "datePublished": published,
        "dateModified": published,
        "author": {"@type": "Organization", "name": site.get("author", "DailyVibeSpec"),
                   "url": site["github_url"]},
        "publisher": {"@type": "Organization", "name": site["title"]},
        "mainEntityOfPage": url,
        "url": url,
        "inLanguage": site["language"],
        "license": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
        "isPartOf": {"@type": "WebSite", "name": site["title"], "url": site["base_url"]},
    }
    if meta.get("tags"):
        article_ld["keywords"] = ", ".join(str(t) for t in meta["tags"])

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home",
             "item": f"{base}/index.html"},
            {"@type": "ListItem", "position": 2, "name": crumb_kind,
             "item": f"{base}/{crumb_href}"},
            {"@type": "ListItem", "position": 3, "name": entry["title"], "item": url},
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in FAQ_ITEMS[:4]
        ],
    }

    meta_line = _meta_line(meta)
    body = f"""    <nav class="crumbs"><a href="../index.html">Home</a> / <a href="{crumb_href}">{crumb_kind}</a> / {html.escape(entry['title'][:60])}</nav>
    <article>
      <header>
        <h1>{html.escape(entry['title'])}</h1>
        <p class="answer-first">{html.escape(answer)}</p>
        <p class="muted">{html.escape(meta_line)} · By {html.escape(site.get('author', 'DailyVibeSpec'))} · Updated {html.escape(published)}</p>
      </header>
      <div class="content">
 {entry['html']}
      </div>
    </article>
 {_faq_html()}
    <p class="back"><a href="{crumb_href}">← All {crumb_kind}</a></p>"""
    return _page(
        site,
        title=entry["title"],
        description=answer[:300],
        canonical_path=entry["path"],
        body=body,
        rel=rel,
        jsonld=[article_ld, breadcrumb_ld, faq_ld],
        og_type="article",
        date_modified=published,
        published=published,
    )


'''

p.write_text(text[:start] + replacement + text[end:], encoding="utf-8")
print(f"_article replaced: {end - start} -> {len(replacement)} chars")
