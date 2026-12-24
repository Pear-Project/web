#!/usr/bin/env python3
"""Build the blog from blog/posts.json: blog/, blog/<slug>/, blog/feed.xml, the "Blog" section of bsd/index.html
(between <!--blog:begin--> and <!--blog:end-->) and the blog entries of sitemap.xml.  Run after editing posts.json.
The header, footer and styles are taken from bsd/index.html, so the pages look like the rest of the site."""
import datetime, html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE = "https://pearos.xyz"
e = lambda t: html.escape(t, quote=True)


def read(p):
    return open(os.path.join(ROOT, p), encoding="utf-8").read()


def write(p, s):
    p = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(s)


def nice(d):
    d = datetime.date.fromisoformat(d)
    return "%d %s %d" % (d.day, d.strftime("%B"), d.year)


def page(depth, title, desc, url, main, ld, kind="website", extra=""):
    shell = read("bsd/index.html")
    head = shell[:shell.index("</head>")]
    top = shell[shell.index("</head>"):shell.index("<main")]
    tail = shell[shell.index("</main>"):]
    tail = re.sub(r"</main><script>\(function\(\)\{\s*function init\(\).*?</script>", "</main>", tail, count=1, flags=re.S)
    tail = re.sub(r'<script[^>]*(?:js\.stripe\.com|pearos-checkout|old-versions)[^>]*></script>', "", tail)
    head = re.sub(r"<script[^>]*(?:js\.stripe\.com|pearos-checkout|old-versions)[^>]*></script>", "", head)
    head = re.sub(r"<title>.*?</title>", lambda m: "<title>%s</title>" % e(title), head, flags=re.S)
    for name, val in (("description", desc), ("twitter:title", title), ("twitter:description", desc)):
        head = re.sub(r'(<meta name="%s" content=")[^"]*' % name, lambda m: m.group(1) + e(val), head)
    for prop, val in (("og:title", title), ("og:description", desc), ("og:url", url), ("og:type", kind)):
        head = re.sub(r'(<meta property="%s" content=")[^"]*' % prop, lambda m: m.group(1) + e(val), head)
    head = re.sub(r'<meta name="keywords"[^>]*>', "", head)
    head = re.sub(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + url, head)
    head = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', "", head, flags=re.S)
    body = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', "", top + "\0" + tail, flags=re.S)
    head += '<link rel="alternate" type="application/rss+xml" title="pearOS blog" href="%s/blog/feed.xml">' % SITE
    head += extra + "".join('<script type="application/ld+json">%s</script>' % json.dumps(x).replace("<", "\\u003c") for x in ld)
    out = head + body.replace("\0", '<main class="flex flex-1 flex-col">' + main)
    if depth != 1:  # the shell is one level deep
        out = re.sub(r"""(["'(])\.\./""", lambda m: m.group(1) + "../" * depth, out)
    return out


def ad():
    shell = read("bsd/index.html")
    i = shell.index(">Advertisement</span>")
    i = shell.rindex("<section", 0, i)
    return shell[i:shell.index("</section>", i) + len("</section>")]


def figure(i):
    u = "../../assets/images/blog/" + i["src"]
    return ('<figure style="margin-top:16px"><a href="%s" target="_blank" rel="noopener"><img src="%s" alt="%s" width="%d" height="%d" '
            'loading="lazy" decoding="async" class="rounded-xl border" style="width:100%%;height:auto"></a></figure>'
            % (u, u, e(i["alt"]), i["width"], i["height"]))


def crumbs(*items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def cards(posts, prefix, h="h2"):
    return "".join(
        '<a class="bg-card text-card-foreground rounded-xl border shadow-sm p-6 hover:bg-accent block" style="margin-top:16px" href="%s%s/">'
        '<time class="text-muted-foreground text-xs" datetime="%s">%s</time><%s class="font-semibold mt-2">%s</%s>'
        '<p class="text-muted-foreground mt-2 text-sm">%s</p></a>'
        % (prefix, p["slug"], p["date"], nice(p["date"]), h, e(p["title"]), h, e(p["description"])) for p in posts)


def main():
    posts = sorted(json.loads(read("blog/posts.json")), key=lambda p: p["date"], reverse=True)
    for p in posts:
        url = "%s/blog/%s/" % (SITE, p["slug"])
        art = ('<section class="py-16 md:py-28 lg:py-20"><article class="container max-w-3xl">'
               '<nav class="text-muted-foreground text-xs" aria-label="Breadcrumb"><a class="hover:underline" href="../../">pearOS</a> / '
               '<a class="hover:underline" href="../">Blog</a></nav>'
               '<h1 class="text-3xl font-semibold mt-3">%s</h1><p class="text-muted-foreground text-xs mt-2"><time datetime="%s">%s</time></p>'
               '<p class="mt-6">%s</p>' % (e(p["title"]), p["date"], nice(p["date"]), e(p["intro"])))
        parts = ['<h2 class="text-xl font-semibold" style="margin-top:32px">%s</h2><p class="text-muted-foreground mt-2">%s</p>%s'
                 % (e(sec[0]), e(sec[1]), figure(sec[2]) if len(sec) > 2 else "") for sec in p["sections"]]
        parts.insert((len(parts) + 1) // 2, '<div style="margin-top:32px">%s</div>' % ad())
        art += "".join(parts)
        art += ('<p class="text-muted-foreground text-sm" style="margin-top:32px">%s</p>'
                '<p class="text-sm" style="margin-top:24px"><a class="text-primary hover:underline" href="../../bsd/">pearOS BSD build</a> · '
                '<a class="text-primary hover:underline" href="https://github.com/pearOS-bsd" target="_blank" rel="noopener noreferrer">Source code</a> · '
                '<a class="text-primary hover:underline" href="../">All posts</a></p></article></section>' % e(p["status"]))
        art += ad()
        ld = [{"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["description"],
               "datePublished": p["date"], "dateModified": p["date"], "mainEntityOfPage": url, "image": SITE + "/assets/hero-desktop.webp",
               "author": {"@type": "Organization", "name": "Pear Software and Services"},
               "publisher": {"@type": "Organization", "name": "Pear Software and Services"}},
              crumbs(("pearOS", SITE + "/"), ("Blog", SITE + "/blog/"), (p["title"], url))]
        write("blog/%s/index.html" % p["slug"], page(2, p["title"] + " — pearOS", p["description"], url, art, ld, "article",
              '<meta property="article:published_time" content="%s">' % p["date"]))
    desc = "News from the development of pearOS: the open-source implementation of macOS on FreeBSD, what works and what does not yet."
    index = ('<section class="py-16 md:py-28 lg:py-20"><div class="container max-w-3xl"><h1 class="text-3xl font-semibold">pearOS blog</h1>'
             '<p class="text-muted-foreground mt-2">%s</p>%s</div></section>' % (e(desc), cards(posts, ""))) + ad()
    write("blog/index.html", page(1, "Blog — pearOS", desc, SITE + "/blog/", index,
                                  [crumbs(("pearOS", SITE + "/"), ("Blog", SITE + "/blog/"))]))
    items = "".join("<item><title>%s</title><link>%s/blog/%s/</link><guid>%s/blog/%s/</guid><pubDate>%s</pubDate><description>%s</description></item>"
                    % (e(p["title"]), SITE, p["slug"], SITE, p["slug"],
                       datetime.date.fromisoformat(p["date"]).strftime("%a, %d %b %Y 00:00:00 +0000"), e(p["description"])) for p in posts)
    write("blog/feed.xml", '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>pearOS blog</title>'
          '<link>%s/blog/</link><description>%s</description>%s</channel></rss>\n' % (SITE, e(desc), items))
    sec = ('<!--blog:begin--><section class="pb-16 md:pb-28" id="blog"><div class="container max-w-4xl">'
           '<h2 class="text-2xl font-semibold">Blog</h2>%s<p class="text-sm" style="margin-top:16px">'
           '<a class="text-primary hover:underline" href="../blog/">All posts</a></p></div></section><!--blog:end-->'
           % cards(posts[:3], "../blog/", "h3"))
    s = read("bsd/index.html")
    s, n = re.subn(r"<!--blog:begin-->.*?<!--blog:end-->", lambda m: sec, s, flags=re.S)
    if not n:
        s, n = re.subn(r'<section class="pb-16 md:pb-28" id="blog">.*?</section>', lambda m: sec, s, count=1, flags=re.S)
    assert n == 1, "no blog section in bsd/index.html"
    write("bsd/index.html", s)
    # the pages above took their shell from bsd/index.html; the section is inside <main>, so it is not copied into them
    sm = read("sitemap.xml")
    sm = re.sub(r"\s*<url>\s*<loc>%s/blog/[^<]*</loc>.*?</url>" % re.escape(SITE), "", sm, flags=re.S)
    urls = [(SITE + "/blog/", posts[0]["date"])] + [("%s/blog/%s/" % (SITE, p["slug"]), p["date"]) for p in posts]
    sm = sm.replace("</urlset>", "".join("  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n" % u for u in urls) + "</urlset>")
    write("sitemap.xml", sm)
    # "Blog" in the header and footer of every page, next to "About"
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "assets"]
        for f in files:
            if not f.endswith((".html", ".php")):
                continue
            p = os.path.relpath(os.path.join(base, f), ROOT)
            s = read(p)
            if re.search(r'href="[^"]*blog/"[^>]*>Blog</a>', s):
                continue
            t = re.sub(r'(<li[^>]*>)?(<a\b[^>]*?href="[^"]*?about/"[^>]*>)About</a>(</li>)?',
                       lambda m: m.group(0) + (m.group(1) or "") + m.group(2).replace("about/", "blog/") + "Blog</a>" + (m.group(3) or ""), s)
            if t != s:
                write(p, t)
    print("posts", len(posts))


if __name__ == "__main__":
    main()
