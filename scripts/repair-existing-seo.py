#!/usr/bin/env python3
"""One-time conservative SEO repairs. Preserve URLs, titles, published content and imagery."""
from pathlib import Path
from collections import Counter, defaultdict
from urllib.parse import urljoin, urlsplit
import html, importlib.util, json, re
ROOT=Path.cwd()
spec=importlib.util.spec_from_file_location("guard",ROOT/"scripts/publish-guard.py")
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
before,pages,files,incoming=g.scan(ROOT)
byurl={u:f for f,u in files.items()}
cats={}
for u,p in pages.items():
    m=g.CATEGORY.fullmatch(urlsplit(u).path)
    if m:
        for href in p.card_links:
            if href:cats[urljoin(g.BASE,href)]=m[1]
labels={"city-guide":"City Guide","news":"News","travel":"Travel","food":"Food","business":"Business","education":"Education","culture":"Culture"}
def q(s):return html.escape(str(s),quote=True)
def append_head(s,addition):
    out,n=re.subn(r'</head\s*>',lambda m:addition+'\n'+m.group(0),s,count=1,flags=re.I)
    if n!=1:raise ValueError("missing head")
    return out
def photos(p):return [im for im in p.images if urlsplit(im.get("src") or "").path!="/assets/rajkot-logo.svg"]
for kind,u,detail in sorted(before):
    if kind not in ("duplicate hero image","missing article image","missing metadata","no contextual inbound article"):continue
    p=pages[u];ph=photos(p)
    print("DETAIL",json.dumps({"kind":kind,"url":u,"detail":detail,"category":cats.get(u),"title":g.norm(p.h1[0]),"images":[{"src":x.get("src"),"alt":x.get("alt"),"width":x.get("width"),"height":x.get("height")} for x in ph],"og":p.val("og:image"),"related":[urljoin(u,l) for l,follow in p.links if follow and g.article(urljoin(u,l)) and g.local(urljoin(u,l))]},ensure_ascii=False))
for u,p in pages.items():
    additions=[]
    if ("missing Breadcrumb schema",u,"") in before and u in cats:
        c=cats[u]
        b={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":g.BASE+"/"},{"@type":"ListItem","position":2,"name":labels[c],"item":g.BASE+"/articles/category/"+c+"/"},{"@type":"ListItem","position":3,"name":g.norm(p.h1[0]),"item":u}]}
        additions.append('<script type="application/ld+json">'+json.dumps(b,ensure_ascii=False).replace("<","\\u003c")+'</script>')
    title=g.norm(p.h1[0]);desc=p.val("description") or p.val("og:description") or p.val("twitter:description")
    ph=photos(p)
    pic=p.val("og:image") or p.val("twitter:image") or (urljoin(u,ph[0].get("src","")) if ph else "")
    alt=p.val("og:image:alt") or p.val("twitter:image:alt") or (ph[0].get("alt","") if ph else "")
    values={"description":desc,"viewport":"width=device-width,initial-scale=1","twitter:card":"summary_large_image","twitter:title":p.val("og:title") or title,"twitter:description":desc,"twitter:image":pic,"twitter:image:alt":alt,"og:title":p.val("twitter:title") or title,"og:description":desc,"og:image":pic,"og:url":u}
    for k,v in values.items():
        if ("missing metadata",u,k) not in before or not v:continue
        if k in ("og:image","twitter:image") and (not pic or (g.article(u) and urlsplit(pic).path.lower().endswith(".svg"))):continue
        if p.meta.get(k):continue # Do not duplicate an existing empty tag.
        additions.append('<meta '+('property' if k.startswith('og:') else 'name')+'="'+q(k)+'" content="'+q(v)+'">')
    if additions:
        f=byurl[u];s=f.read_text(encoding="utf-8");f.write_text(append_head(s,'\n'.join(additions)),encoding="utf-8")
# Contextual links: reciprocate only explicit, meaningful related-article references.
# Leave ambiguous cases for editorial review rather than add unrelated links.
for kind,u,_ in sorted(before):
    if kind!="no contextual inbound article":continue
    p=pages[u];c=cats.get(u)
    candidates=[]
    for href,follow in p.links:
        dest=urljoin(u,href)
        if not follow or dest==u or dest not in byurl or not g.article(dest):continue
        if cats.get(dest)!=c:continue
        source=byurl[dest].read_text(encoding="utf-8")
        if not re.search(r'</main\s*>',source,re.I):continue
        # Compare subject words; avoid generic city/guide matches.
        stop=set("rajkot india gujarat guide online how to in and for a the of from with best 2026 2027 application registration check booking complete visit".split())
        tokens=lambda x:set(re.findall(r"[a-z0-9]+",x.lower()))-stop
        common=tokens(g.norm(p.h1[0]))&tokens(g.norm(pages[dest].h1[0]))
        if not common:continue
        candidates.append((len(common),dest))
    if not candidates:continue
    _,dest=max(candidates)
    f=byurl[dest];s=f.read_text(encoding="utf-8")
    link='<p class="related">Related guide: <a href="'+q(urlsplit(u).path)+'">'+q(g.norm(p.h1[0]))+'</a>.</p>\n'
    s,n=re.subn(r'</main\s*>',lambda m:link+m.group(0),s,count=1,flags=re.I)
    if n==1:f.write_text(s,encoding="utf-8");print("LINK",dest,u)
after,*_=g.scan(ROOT)
if after-before:raise SystemExit("Unexpected new findings: "+json.dumps(sorted(after-before),ensure_ascii=False))
print("BEFORE",json.dumps(dict(Counter(i[0] for i in before)),sort_keys=True))
print("AFTER",json.dumps(dict(Counter(i[0] for i in after)),sort_keys=True))
for i in sorted(after):print("REMAINING",json.dumps(i,ensure_ascii=False))
