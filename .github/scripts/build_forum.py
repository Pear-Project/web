#!/usr/bin/env python3
"""Build the forum (forum/ and forum/<number>/) from the GitHub Discussions of the site's repository, in the design of the site
(header, footer and styles of bsd/index.html, through build_blog.page), and put its pages in sitemap.xml and "Forum" in the menus.
Needs GH_TOKEN (or GITHUB_TOKEN).  Replies are written in the page with giscus when its GitHub App is installed on the
repository, else the page links to GitHub; a build notices the installation by itself."""
import datetime, json, os, re, shutil, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_blog as site
from build_blog import SITE, ROOT, e, read, write

OWNER, NAME = os.environ.get("GITHUB_REPOSITORY", "Pear-Project/web").split("/")
REPO = "%s/%s" % (OWNER, NAME)
NEW = "https://github.com/%s/discussions/new?category=general" % REPO
# The forum is switched off.  To bring it back: set ENABLED = True, uncomment the triggers in .github/workflows/forum.yml
# and run this script once (it rebuilds forum/, uncomments "Forum" in the menus and fills sitemap.xml again).
ENABLED = False
LINK = r'<a\b[^>]*?href="[^"]*?forum/"[^>]*>Forum</a>'


def pages():
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "assets"]
        for f in files:
            if f.endswith((".html", ".php")):
                yield os.path.relpath(os.path.join(base, f), ROOT)


def switch_off():
    """Take the forum off the site: menu links commented out, its pages and sitemap entries removed."""
    shutil.rmtree(os.path.join(ROOT, "forum"), ignore_errors=True)
    for p in pages():
        s = read(p)
        new = re.sub(r"(?<!<!--forum )" + LINK, lambda m: "<!--forum %s forum-->" % m.group(0), s)
        if new != s:
            write(p, new)
    sm = read("sitemap.xml")
    write("sitemap.xml", re.sub(r"\s*<url>\s*<loc>%s/forum/[^<]*</loc>.*?</url>" % re.escape(SITE), "", sm, flags=re.S))
QUERY = """query($o:String!,$n:String!,$after:String){repository(owner:$o,name:$n){id discussions(first:50,after:$after,orderBy:{field:UPDATED_AT,direction:DESC}){
pageInfo{hasNextPage endCursor} nodes{number title url createdAt updatedAt bodyHTML bodyText author{login avatarUrl} category{name id}
comments(first:100){totalCount nodes{bodyHTML createdAt isMinimized author{login avatarUrl}
replies(first:50){nodes{bodyHTML createdAt isMinimized author{login avatarUrl}}}}}}}}}"""


def fetch():
    token = os.environ.get("GH_TOKEN") or os.environ["GITHUB_TOKEN"]
    out, after, rid = [], None, None
    while True:
        req = urllib.request.Request("https://api.github.com/graphql",
                                     json.dumps({"query": QUERY, "variables": {"o": OWNER, "n": NAME, "after": after}}).encode(),
                                     {"Authorization": "bearer " + token, "User-Agent": "forum-build"})
        r = json.load(urllib.request.urlopen(req, timeout=60))
        if r.get("errors"):
            sys.exit("GraphQL: %s" % r["errors"])  # never build an empty forum from a failed query
        repo = r["data"]["repository"]
        rid, d = repo["id"], repo["discussions"]
        out += d["nodes"]
        if not d["pageInfo"]["hasNextPage"]:
            return rid, out
        after = d["pageInfo"]["endCursor"]


def giscus_installed():
    try:
        urllib.request.urlopen(urllib.request.Request("https://giscus.app/api/discussions/categories?repo=" + REPO,
                                                      headers={"User-Agent": "forum-build"}), timeout=30)
        return True
    except Exception:
        return False


def who(a):
    return (e(a["login"]), e(a["avatarUrl"])) if a else ("deleted user", "")


def body(h):
    return re.sub(r"<a ", '<a rel="nofollow ugc" ', h)


def message(c, nested=False):
    if c.get("isMinimized"):
        return ""
    name, avatar = who(c["author"])
    img = '<img src="%s&amp;s=64" alt="" width="32" height="32" loading="lazy" style="border-radius:999px">' % avatar if avatar else ""
    return ('<div class="bg-card text-card-foreground rounded-xl border shadow-sm p-4 fm" style="margin-top:12px%s">'
            '<div style="display:flex;align-items:center;gap:10px">%s<span class="font-semibold text-sm">%s</span>'
            '<time class="text-muted-foreground text-xs" datetime="%s">%s</time></div><div class="fm-body text-sm" style="margin-top:8px">%s</div></div>'
            % (";margin-left:clamp(16px,6%,56px)" if nested else "", img, name, c["createdAt"], site.nice(c["createdAt"][:10]), body(c["bodyHTML"])))


CSS = ("<style>.fm-body{overflow-wrap:anywhere}.fm-body p,.fm-body ul,.fm-body ol,.fm-body pre,.fm-body blockquote{margin-top:.6em}"
       ".fm-body ul{list-style:disc;padding-left:1.4em}.fm-body ol{list-style:decimal;padding-left:1.4em}.fm-body a{text-decoration:underline}"
       ".fm-body pre{overflow:auto;padding:12px;border-radius:8px;border:1px solid var(--border);background:var(--muted)}"
       ".fm-body code{font-family:ui-monospace,monospace;font-size:.92em}.fm-body blockquote{border-left:3px solid var(--border);padding-left:12px;color:var(--muted-foreground)}"
       ".fm-body img{max-width:100%;height:auto}.fm-btn{display:inline-block;margin-top:20px;padding:10px 18px;border-radius:999px;border:1px solid var(--border);"
       "background:var(--foreground);color:var(--background);font-size:.875rem;font-weight:600;cursor:pointer}</style>")


def reply_box(t, repo_id, live):
    if not live:
        return '<a class="fm-btn" href="%s" target="_blank" rel="noopener">Reply on GitHub</a>' % t["url"]
    attrs = {"data-repo": REPO, "data-repo-id": repo_id, "data-mapping": "number", "data-term": str(t["number"]),
             "data-reactions-enabled": "1", "data-input-position": "bottom", "data-lang": "en"}
    return ('<button type="button" class="fm-btn" id="fm-reply">Reply</button><div id="fm-live" style="margin-top:16px"></div><script>'
            'document.getElementById("fm-reply").onclick=function(){var s=document.createElement("script"),a=%s;for(var k in a)s.setAttribute(k,a[k]);'
            'var dark=document.documentElement.classList.contains("dark");s.setAttribute("data-theme",%s+(dark?"-dark":"")+".css");'
            's.src="https://giscus.app/client.js";s.crossOrigin="anonymous";s.async=true;this.remove();var th=document.getElementById("fm-thread");if(th)th.style.display="none";'
            'document.getElementById("fm-live").appendChild(s);};</script>'
            % (json.dumps(attrs), json.dumps(SITE + "/assets/css/giscus")))


def main():
    if not ENABLED:
        switch_off()
        print("forum: switched off")
        return
    for p in pages():
        s = read(p)
        new = re.sub(r"<!--forum (" + LINK + r") forum-->", r"\1", s)
        if new != s:
            write(p, new)
    os.makedirs(os.path.join(ROOT, "forum"), exist_ok=True)
    repo_id, topics = fetch()
    live = giscus_installed()
    for d in os.listdir(os.path.join(ROOT, "forum")):
        if d.isdigit():
            shutil.rmtree(os.path.join(ROOT, "forum", d))  # deleted discussions disappear
    rows, urls = "", [(SITE + "/forum/", datetime.date.today().isoformat())]
    for t in topics:
        url = "%s/forum/%d/" % (SITE, t["number"])
        desc = " ".join(t["bodyText"].split())[:155] or t["title"]
        name, _ = who(t["author"])
        replies = sum(1 + len(c["replies"]["nodes"]) for c in t["comments"]["nodes"])
        urls.append((url, t["updatedAt"][:10]))
        rows += ('<a class="bg-card text-card-foreground rounded-xl border shadow-sm p-6 hover:bg-accent block" style="margin-top:12px" href="%d/">'
                 '<span class="text-muted-foreground text-xs">%s · %s · %s</span><h2 class="font-semibold mt-2">%s</h2>'
                 '<p class="text-muted-foreground mt-2 text-sm">%s</p><span class="text-muted-foreground text-xs">%d repl%s</span></a>'
                 % (t["number"], e(t["category"]["name"]), name, site.nice(t["updatedAt"][:10]), e(t["title"]), e(desc),
                    replies, "y" if replies == 1 else "ies"))
        first = message(t)  # stays when giscus takes the place of the replies (it does not show the opening post)
        thread = "".join(message(c) + "".join(message(r, True) for r in c["replies"]["nodes"]) for c in t["comments"]["nodes"])
        main_html = CSS + ('<section class="py-16 md:py-28 lg:py-20"><article class="container max-w-3xl">'
                           '<nav class="text-muted-foreground text-xs" aria-label="Breadcrumb"><a class="hover:underline" href="../../">pearOS</a> / '
                           '<a class="hover:underline" href="../">Forum</a></nav><h1 class="text-3xl font-semibold mt-3">%s</h1>'
                           '@@FIRST@@<div id="fm-thread">@@THREAD@@</div>@@REPLY@@</article></section>' % e(t["title"])) + site.ad()
        ld = [{"@context": "https://schema.org", "@type": "DiscussionForumPosting", "headline": t["title"], "url": url,
               "datePublished": t["createdAt"], "dateModified": t["updatedAt"], "text": " ".join(t["bodyText"].split())[:5000],
               "author": {"@type": "Person", "name": (t["author"] or {}).get("login", "deleted user")},
               "commentCount": replies},
              site.crumbs(("pearOS", SITE + "/"), ("Forum", SITE + "/forum/"), (t["title"], url))]
        page = site.page(2, t["title"] + " — pearOS forum", desc, url, main_html, ld, "article")
        # user text goes in after the relative paths of the shell were rewritten, so it is left as written
        write("forum/%d/index.html" % t["number"], page.replace("@@FIRST@@", first).replace("@@THREAD@@", thread).replace("@@REPLY@@", reply_box(t, repo_id, live)))
    desc = "The pearOS forum: questions, ideas and news about pearOS, the open-source implementation of macOS on FreeBSD."
    index = CSS + ('<section class="py-16 md:py-28 lg:py-20"><div class="container max-w-3xl"><h1 class="text-3xl font-semibold">pearOS forum</h1>'
                   '<p class="text-muted-foreground mt-2">%s</p><a class="fm-btn" href="%s" target="_blank" rel="noopener">New topic</a>@@ROWS@@</div></section>'
                   % (e(desc), NEW)) + site.ad()
    page = site.page(1, "Forum — pearOS", desc, SITE + "/forum/", index, [site.crumbs(("pearOS", SITE + "/"), ("Forum", SITE + "/forum/"))])
    write("forum/index.html", page.replace("@@ROWS@@", rows or '<p class="text-muted-foreground mt-6">No topics yet.</p>'))
    sm = read("sitemap.xml")
    sm = re.sub(r"\s*<url>\s*<loc>%s/forum/[^<]*</loc>.*?</url>" % re.escape(SITE), "", sm, flags=re.S)
    sm = sm.replace("</urlset>", "".join("  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n" % u for u in urls) + "</urlset>")
    write("sitemap.xml", sm)
    for base, dirs, files in os.walk(ROOT):  # "Forum" after "Blog" in the menus
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "assets"]
        for f in files:
            if not f.endswith((".html", ".php")):
                continue
            p = os.path.relpath(os.path.join(base, f), ROOT)
            s = read(p)
            if re.search(r'href="[^"]*forum/"[^>]*>Forum</a>', s):
                continue
            new = re.sub(r'(<li[^>]*>)?(<a\b[^>]*?href="[^"]*?blog/"[^>]*>)Blog</a>(</li>)?',
                         lambda m: m.group(0) + (m.group(1) or "") + m.group(2).replace("blog/", "forum/") + "Forum</a>" + (m.group(3) or ""), s)
            if new != s:
                write(p, new)
    print("topics", len(topics), "giscus", live)


main()
