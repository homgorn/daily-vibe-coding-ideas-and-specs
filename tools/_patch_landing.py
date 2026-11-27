import pathlib

p = pathlib.Path("src/engine/publish/site.py")
text = p.read_text(encoding="utf-8")

start = text.index('    landing = f"""    <section class="hero">')
end = text.index("    # 404\n", start)

replacement = '''    landing = f"""    <section class="hero">
      <h1>{html.escape(site['title'])} — daily vibe coding ideas with agent-ready specs</h1>
      <p class="answer-first">{html.escape(ANSWER_FIRST)}</p>
      <p class="muted">{html.escape(site['tagline'])}</p>
      <p><a class="cta" href="ideas/index.html">Browse ideas</a> · <a href="specs/index.html">Read specs</a> · <a href="{html.escape(site['github_url'])}">Source on GitHub</a></p>
    </section>
    <div class="stats">
      <div class="stat"><b>{kpi['items_today']}</b><span>items today</span></div>
      <div class="stat"><b>{kpi['ideas']}</b><span>ideas total</span></div>
      <div class="stat"><b>{kpi['specs']}</b><span>specs total</span></div>
    </div>
 {_facts_html()}
 {_comparison_html()}
    <h2 class="section-title">Latest ideas</h2>
    <ul class="cards">
 {latest_ideas}
    </ul>
    <h2 class="section-title">Latest specs</h2>
    <ul class="cards">
 {latest_specs}
    </ul>
 {_faq_html()}
 """
    landing_jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": site["title"],
            "description": ANSWER_FIRST,
            "url": site["base_url"] + "/",
            "inLanguage": site["language"],
            "license": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
        },
        {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": site["title"],
            "url": site["base_url"] + "/",
            "sameAs": [site["github_url"]],
        },
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in FAQ_ITEMS
            ],
        },
    ]
    (out_dir / "index.html").write_text(
        _page(site, title=site["title"], description=ANSWER_FIRST,
              canonical_path="index.html", body=landing, jsonld=landing_jsonld),
        encoding="utf-8")

'''

p.write_text(text[:start] + replacement + text[end:], encoding="utf-8")
print(f"landing replaced: {end - start} -> {len(replacement)} chars")
