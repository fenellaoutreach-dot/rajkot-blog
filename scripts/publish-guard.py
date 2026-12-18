#!/usr/bin/env python3
"""Fast deterministic publishing guard. Python standard library only.
Compare source regressions against the last accepted commit, then optionally
check the changed live routes. Existing debt is visible, not silently erased.
"""
import argparse
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import hashlib, io, json, os, re, subprocess, tarfile, tempfile, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

BASE = "https://rajkot.blog"
HOME_H1 = "Rajkot News, Travel, Food, Business & Education"
ARTICLE = re.compile(r"^/articles/[a-z0-9-]+$")
ARCHIVE = re.compile(r"^/articles/(?:page/\d+/)?$")
CATEGORY = re.compile(r"^/articles/category/([a-z-]+)/(?:page/\d+/)?$")
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
SOCIAL = ("twitter:card","twitter:title","twitter:description","twitter:image","twitter:image:alt",
          "og:title","og:description","og:image","og:url")
def norm(v): return " ".join(v.split())
def local(u): return urlsplit(u).hostname in ("rajkot.blog","www.rajkot.blog")
def route(u): return urlsplit(u).path.rstrip("/") or "/"
def article(u): return bool(ARTICLE.fullmatch(urlsplit(u).path))
def resolve(root, url):
    p = unquote(urlsplit(url).path).strip("/")
    if ".." in Path(p).parts or "\\" in p: return None
    choices = [p, p+"/index.html", p+".html"] if p else ["index.html"]
    for name in choices:
        f = root / name
        if f.is_file() and f.resolve().is_relative_to(root.resolve()): return f
    return None
def read_sitemap(root):
    return [x.text or "" for x in ET.parse(root/"sitemap.xml").getroot().findall(".//{*}loc")]
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[]; self.links=set(); self.images=[]; self.assets=set()
        self.meta=defaultdict(list); self.canon=[]; self.ids=Counter()
        self.titles=[]; self.h1=[]; self.h1id=[]; self.main=[]; self.schemas=[]; self.headings=[]
        self.width=0; self.card_links=[]; self.current_card=None; self.schema_buf=None
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if self.stack:
            self.stack[-1][1]+=1
            self.width=max(self.width,self.stack[-1][1])
        if tag not in VOID: self.stack.append([tag,0])
        if a.get("id"): self.ids[a["id"]]+=1
        if tag=="meta":
            k=a.get("name") or a.get("property")
            if k: self.meta[k.lower()].append(a.get("content") or "")
        if tag=="link" and "canonical" in (a.get("rel") or "").lower().split(): self.canon.append(a.get("href"))
        if tag=="title": self.titles.append("")
        if tag=="h1": self.h1.append("");self.h1id.append(a.get("id"))
        if tag in ("h1","h2","h3","h4","h5","h6"): self.headings.append([tag,""])
        if tag=="script" and a.get("type")=="application/ld+json": self.schema_buf=""
        if tag=="article" and "card" in (a.get("class") or "").split(): self.current_card=""
        if tag=="a" and a.get("href"):
            href=a["href"]; self.links.add((href,"nofollow" not in (a.get("rel") or "").lower().split()))
            if self.current_card=="" and ARTICLE.fullmatch(urlsplit(href).path): self.current_card=href
        if tag=="img":
            self.images.append(a)
            if a.get("src"): self.assets.add(a["src"])
        if tag in ("img","source") and a.get("srcset") and not a["srcset"].startswith("data:"):
            self.assets.update(s.strip().split()[0] for s in a["srcset"].split(",") if s.strip())
        if tag=="script" and a.get("src"): self.assets.add(a["src"])
        if tag=="link" and a.get("href") and set((a.get("rel") or "").split())&{"stylesheet","icon"}: self.assets.add(a["href"])
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in VOID: self.handle_endtag(tag)
    def handle_endtag(self,tag):
        if tag=="script" and self.schema_buf is not None:
            try:self.schemas.append(json.loads(self.schema_buf))
            except ValueError:self.schemas.append(None)
            self.schema_buf=None
        if tag=="article" and self.current_card is not None:
            self.card_links.append(self.current_card);self.current_card=None
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                del self.stack[i:];break
    def handle_data(self,s):
        tags=[x[0] for x in self.stack]
        if "title" in tags and self.titles:self.titles[-1]+=s
        if "h1" in tags and self.h1:self.h1[-1]+=s
        if self.headings and self.headings[-1][0] in tags:self.headings[-1][1]+=s
        if self.schema_buf is not None:self.schema_buf+=s
        if "main" in tags and not {"script","style","nav"}&set(tags):self.main.append(s)
    def val(self,k):return self.meta.get(k,[""])[0]
def parse(text):
    p=Page();p.feed(text);p.close();return p
def types(obj):
    if isinstance(obj,dict):
        v=obj.get("@type",[])
        yield from ([v] if isinstance(v,str) else v if isinstance(v,list) else [])
        for x in obj.values():yield from types(x)
    elif isinstance(obj,list):
        for x in obj:yield from types(x)
def image_key(u):
    q=urlsplit(u)
    if q.hostname in ("upload.wikimedia.org","thumb.wikimedia.org"):
        p=unquote(q.path);parts=p.split("/")
        return "commons:"+ (parts[-2] if "/thumb/" in p and len(parts)>2 else parts[-1])
    return (q.netloc+unquote(q.path)).lower()
def scan(root):
    issues=set();pages={};files={};incoming=defaultdict(set);links=[]
    archive=Counter();category=Counter();title_map=defaultdict(list);hero_map=defaultdict(list);body_map=defaultdict(list)
    def bad(kind,u,detail=""):issues.add((kind,u,str(detail)))
    urls=read_sitemap(root)
    for u,n in Counter(urls).items():
        if n>1:bad("duplicate sitemap URL",u)
    for u in sorted(set(urls)):
        q=urlsplit(u)
        if q.scheme!="https" or q.netloc!="rajkot.blog" or q.query or q.fragment or q.path.endswith(".html"):
            bad("invalid sitemap canonical",u);continue
        f=resolve(root,u)
        if not f:bad("missing sitemap source",u);continue
        files[f]=u
        p=pages[u]=parse(f.read_text(encoding="utf-8"))
        if p.canon!=[u]:bad("canonical",u)
        if len(p.h1)!=1 or not norm(p.h1[0]):bad("H1",u)
        for heading,n in Counter(norm(t).casefold() for _,t in p.headings if norm(t)).items():
            if n>1:bad("identical headings",u,heading)
        if u==BASE+"/" and (p.h1id!=["homepage-heading"] or [norm(x) for x in p.h1]!=[HOME_H1]):bad("homepage H1 contract",u)
        if len(p.titles)!=1 or not norm(p.titles[0]):bad("title",u)
        else:title_map[norm(p.titles[0]).casefold()].append(u)
        if len(p.titles)==1 and len(norm(p.titles[0]))>60:bad("title exceeds editorial target",u)
        if p.val("description") and not 120<=len(norm(p.val("description")))<=159:bad("description outside editorial target",u)
        for k in ("description","viewport",*SOCIAL):
            if not p.val(k):bad("missing metadata",u,k)
            if len(p.meta.get(k,[]))>1:bad("duplicate metadata",u,k)
        if p.val("og:url")!=u:bad("og:url",u)
        if "noindex" in p.val("robots").lower():bad("noindex",u)
        if any(x is None for x in p.schemas):bad("invalid JSON-LD",u)
        for k,n in p.ids.items():
            if n>1:bad("duplicate HTML id",u,k)
        if p.width>60:bad("wide DOM",u)  # only a regression signal; not a Lighthouse measurement
        for href,follow in p.links:links.append((u,href,follow))
        for href in p.assets|{p.val("og:image"),p.val("twitter:image")}:
            if href and local(urljoin(u,href)) and not resolve(root,urljoin(u,href)):bad("missing local asset",u,href)
        photos=[im for im in p.images if urlsplit(im.get("src") or "").path!="/assets/rajkot-logo.svg"]
        for im in p.images:
            src=im.get("src") or ""
            if "alt" not in im:bad("missing image alt",u,src)
            if not im.get("width") or not im.get("height"):bad("missing image dimensions",u,src)
            if not src and not im.get("srcset"):bad("missing image source",u)
        for im in photos[1:]:
            if im.get("loading")!="lazy":bad("later image not lazy",u,im.get("src"))
        if article(u):
            ts=set(types(p.schemas))
            if not ts&{"Article","NewsArticle","BlogPosting"}:bad("missing Article schema",u)
            if "BreadcrumbList" not in ts:bad("missing Breadcrumb schema",u)
            if not photos:bad("missing article image",u)
            else:
                if photos[0].get("loading")=="lazy":bad("lazy lead image",u)
                hero_map[image_key(urljoin(u,photos[0].get("src") or ""))].append(u)
            if urlsplit(p.val("twitter:image")).path.lower().endswith(".svg"):bad("SVG social image",u)
            main=norm(" ".join(p.main))
            if main:body_map[hashlib.sha256(main.encode()).hexdigest()].append(u)
        if ARCHIVE.fullmatch(q.path) or CATEGORY.fullmatch(q.path):
            if len(p.card_links)>24:bad("archive card limit",u)
            for href in p.card_links:
                if not href:bad("unlinked archive card",u);continue
                target=BASE+urlsplit(href).path
                (archive if ARCHIVE.fullmatch(q.path) else category)[target]+=1
    for u,href,follow in links:
        target=urljoin(u,href)
        if not local(target):continue
        q=urlsplit(target)
        if q.path=="/cdn-cgi/l/email-protection":continue
        f=resolve(root,target)
        if not f:bad("missing internal target",u,href);continue
        dest=files.get(f)
        if dest and dest!=u and follow:incoming[dest].add(u)
        if dest and q.fragment and unquote(q.fragment) not in pages[dest].ids:
            # Historic hash category routes are intentionally supported by browser routing.
            if not (dest==BASE+"/articles/" and q.fragment in {"news","travel","food","education","business","culture","city-guide"}):
                bad("missing fragment target",u,href)
    for u,p in pages.items():
        if u!=BASE+"/" and not incoming[u]:bad("orphan URL",u)
        if article(u):
            if archive[u]!=1:bad("archive inventory mismatch",u,archive[u])
            if category[u]!=1:bad("category inventory mismatch",u,category[u])
            if len(incoming[u])<2:bad("weak inbound linking",u)
            if not any(article(x) for x in incoming[u]):bad("no contextual inbound article",u)
    for counts,label in [(title_map,"duplicate page title"),(hero_map,"duplicate hero image"),(body_map,"identical article body")]:
        for same in counts.values():
            if len(same)>1:
                for u in same:bad(label,u)
    return issues,pages,files,incoming
def baseline(ref,root):
    data=subprocess.check_output(["git","archive","--format=tar",ref],cwd=root)
    with tempfile.TemporaryDirectory() as d:
        with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(d,filter="data")
        old,pages,_,_=scan(Path(d))
    return old,set(pages)
def changed_files(ref,root):
    return set(subprocess.check_output(["git","diff","--name-only",ref,"--"],cwd=root,text=True).splitlines())
def summary(title,lines):
    print(title+"\n"+"\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf-8") as f:f.write("## "+title+"\n\n"+"\n".join(lines)+"\n\n")
def preflight(root,ref):
    now,pages,files,incoming=scan(root)
    old,old_urls=baseline(ref,root)
    new=now-old
    changed=changed_files(ref,root)
    new_pages=set(pages)-old_urls
    for path in changed:
        if path != "articles/index.html" and re.fullmatch(r"articles/[a-z0-9-]+\.html",path) and (root/path).is_file() and BASE+"/"+path[:-5] not in pages:
            new.add(("article missing from sitemap",BASE+"/"+path[:-5],""))
    for u in old_urls-set(pages):new.add(("removed sitemap URL requires separate review",u,""))
    # Do not permit publication of a new article with legacy debt.
    new|={i for i in now if i[1] in new_pages}
    counts=Counter(i[0] for i in now)
    summary("Fast publish guard",[f"- Sitemap pages: {len(pages)}",f"- New pages: {len(new_pages)}",f"- New structural defects: {len(new)}",
      f"- Existing findings retained for cleanup: {len(now-new)}",
      "- Current findings by type: "+json.dumps(dict(sorted(counts.items())))])
    for i in sorted(now):
        if i[0]=="identical headings":print("HEADING:",json.dumps(i,ensure_ascii=True))
    for i in sorted(new):print("BLOCK:",json.dumps(i,ensure_ascii=True))
    if new:raise SystemExit(1)
    return pages,files,changed
def fetch(url):
    with urlopen(Request(url,headers={"User-Agent":"RajkotBlog-PublishGuard/1.0"}),timeout=10) as res:
        if res.status!=200 or res.url!=url:raise ValueError("noncanonical live response: "+res.url)
        return res.read(2_000_000).decode("utf-8","replace")
def live_smoke(root,ref):
    pages,files,changed=preflight(root,ref)
    routes={u for f,u in files.items() if str(f.relative_to(root)) in changed}
    if not routes and "sitemap.xml" not in changed:
        summary("Live smoke",["- No changed sitemap HTML routes; nightly full audit remains active."]);return
    routes|={BASE+"/",BASE+"/articles/"}
    expected=set(read_sitemap(root))
    def check(u):
        try:
            p=parse(fetch(u));e=pages[u]
            if p.canon!=[u] or [norm(x) for x in p.h1]!=[norm(x) for x in e.h1] or p.titles!=e.titles or p.val("description")!=e.val("description"):return (u,"metadata differs from source")
            if [(tag,norm(t)) for tag,t in p.headings]!=[(tag,norm(t)) for tag,t in e.headings]:return (u,"headings differ from source")
            if any(p.val(k)!=e.val(k) for k in SOCIAL):return (u,"social metadata differs from source")
            if article(u):
                if p.schemas!=e.schemas:return (u,"structured data differs from source")
                relevant=lambda page:{urljoin(u,h) for h,follow in page.links if follow and local(urljoin(u,h)) and article(urljoin(u,h))}
                if relevant(p)!=relevant(e):return (u,"article links differ from source")
                photo_src=lambda page:[im.get("src") for im in page.images if urlsplit(im.get("src") or "").path!="/assets/rajkot-logo.svg"]
                if photo_src(p)!=photo_src(e):return (u,"article images differ from source")
            return None
        except Exception as e:return (u,str(e))
    # Compare expected sitemap, not a cached HTTP 200 alone. Bounded retries for deployment.
    errors=[]
    for attempt in range(8):
        try:
            loc={x.text for x in ET.fromstring(fetch(BASE+"/sitemap.xml")).findall(".//{*}loc")}
            if loc!=expected:raise ValueError("live sitemap differs from source")
            with ThreadPoolExecutor(max_workers=8) as pool:errors=[x for x in pool.map(check,sorted(routes)) if x]
            if not errors:break
        except Exception as e:errors=[("sitemap",str(e))]
        if attempt<7:time.sleep(10)
    summary("Live smoke",[f"- Changed and entry routes: {len(routes)}",f"- Unverified routes/issues: {len(errors)}","- Full live link, external image and performance checks remain in the daily audit."])
    for e in errors:print("LIVE:",json.dumps(e))
    if errors:raise SystemExit(1)
def self_test():
    p=parse('<title>Test</title><meta name="twitter:image:alt" content="Image"><link rel="canonical" href="https://rajkot.blog/"><main><h1 id="a">Hello</h1><a href="/test">Link</a><script type="application/ld+json">{"@type":"Article"}</script><article class="card"><a href="/articles/test">Card</a></article><img src="/a.jpg" width="1" height="2" alt="x"></main>')
    assert p.h1==["Hello"] and p.canon==[BASE+"/"] and p.card_links==["/articles/test"]
    assert "Article" in set(types(p.schemas)) and p.val("twitter:image:alt")=="Image"
    assert image_key("https://thumb.wikimedia.org/wikipedia/commons/thumb/a/b/Example.jpg/960px-Example.jpg")==image_key("https://upload.wikimedia.org/wikipedia/commons/a/b/Example.jpg")
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);(root/"sitemap.xml").write_text("<urlset><url><loc>"+BASE+"/</loc></url></urlset>")
        (root/"index.html").write_text('<title>Test</title><link rel="canonical" href="'+BASE+'/"><h1 id="homepage-heading">'+HOME_H1+'</h1><a href="/missing">Bad</a><img src="/missing.png" alt="x">')
        findings,*_=scan(root)
        assert ("missing internal target",BASE+"/","/missing") in findings
        assert ("missing local asset",BASE+"/","/missing.png") in findings
        assert ("missing image dimensions",BASE+"/","/missing.png") in findings
        assert ("homepage H1 contract",BASE+"/","") not in findings
        assert ("missing metadata",BASE+"/","twitter:image:alt") in findings
        (root/"index.html").write_text('<h1>Unique title</h1><h2>Repeated &amp; heading</h2><h3> repeated <span>&amp;</span> heading </h3><h4>Different</h4>')
        findings,*_=scan(root)
        assert ("identical headings",BASE+"/","repeated & heading") in findings
        assert not any(i[0]=="identical headings" and i[2]=="different" for i in findings)
    print("Guard self-tests passed.")
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--base");ap.add_argument("--live",action="store_true");ap.add_argument("--self-test",action="store_true")
    a=ap.parse_args()
    if a.self_test:self_test()
    if a.base:
        (live_smoke if a.live else preflight)(Path.cwd(),a.base)
    elif not a.self_test:ap.error("--base is required")
