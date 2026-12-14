#!/usr/bin/env python3
import json,re,html,hashlib,io
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request,urlopen
from PIL import Image,ImageOps
ROOT=Path.cwd()
DATA=json.loads((ROOT/"scripts/g20-2026-12-14.json").read_text())
SITE="https://rajkot.blog"
DATE="2026-12-14"
DISPLAY="14 December 2026"
def read(p):return (ROOT/p).read_text(encoding="utf-8")
def write(p,s):
    f=ROOT/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s,encoding="utf-8")
def e(s):return html.escape(str(s),quote=True)
def url(a):return SITE+"/articles/"+a["slug"]
def cat(a):return "/articles/category/"+a["cat"].lower()+"/"
def meta(n,v,prop=False):return '<meta '+('property' if prop else 'name')+'="'+n+'" content="'+e(v)+'">'
def schema(x):return '<script type="application/ld+json">'+json.dumps(x,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")+'</script>'
def fetch(u):
    with urlopen(Request(u,headers={"User-Agent":"RajkotBlogEditorial/1.0 (https://rajkot.blog/contact/)","Accept":"image/*"}),timeout=25) as r:
        b=r.read(25_000_001)
        if len(b)>25_000_000:raise ValueError("oversize image")
        return b
xml=read("sitemap.xml")
style=re.search(r"<style>[\s\S]*?</style>",read("articles/polo-forest-gujarat-weekend-trip-guide.html")).group()
existing=[p.read_text(encoding="utf-8") for p in (ROOT/"articles").glob("*.html")]
for a in DATA:
    if url(a)+"</loc>" in xml or (ROOT/("articles/"+a["slug"]+".html")).exists():raise ValueError("duplicate "+a["slug"])
    # Verify the image license against Commons before using the current photo.
    params={"action":"query","format":"json","formatversion":"2","prop":"imageinfo","iiprop":"url|extmetadata","titles":"File:"+a["photo"]}
    try:
        with urlopen(Request("https://commons.wikimedia.org/w/api.php?"+urlencode(params),headers={"User-Agent":"RajkotBlogEditorial/1.0 (https://rajkot.blog/contact/)"}),timeout=20) as r:
            page=json.load(r)["query"]["pages"][0]
        md=page["imageinfo"][0]["extmetadata"]
        lic=md.get("LicenseShortName",{}).get("value","")
        licurl=md.get("LicenseUrl",{}).get("value","")
        if "godl" not in lic.lower() and "government open data" not in lic.lower() and "data.gov.in" not in licurl:raise ValueError("GODL not confirmed: "+lic)
        a["verified_license_url"]="https://data.gov.in/government-open-data-license-india"
    except Exception as ex:
        print("CURRENT_PHOTO_UNAVAILABLE",repr(ex))
        a.update(photo="P20230909AS-1034 (53234691546).jpg",author="Adam Schultz / The White House",license="pd",alt="Archive: Joe Biden, Narendra Modi and Luiz Inacio Lula da Silva at the 2023 New Delhi G20, not the 2026 Miami summit",verified_license_url="https://commons.wikimedia.org/wiki/File:P20230909AS-1034_(53234691546).jpg")
    n=a["photo"].replace(" ","_");q=quote(n);h=hashlib.md5(n.encode()).hexdigest();stem=h[0]+"/"+h[:2]+"/"+q
    if any(n in s or q in s for s in existing):raise ValueError("image already used: "+n)
    orig="https://upload.wikimedia.org/wikipedia/commons/"+stem
    thumb="https://thumb.wikimedia.org/wikipedia/commons/thumb/"+stem+"/960px-"+q
    try:
        try:b=fetch(thumb)
        except Exception:b=fetch(orig)
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert("RGB")
        if im.width<600 or im.height<360:raise ValueError("low resolution")
        im.thumbnail((1280,1600),Image.Resampling.LANCZOS)
        w,h=im.size
        p=ROOT/"assets"/"editorial-2026-12"/(a["slug"]+".webp");p.parent.mkdir(parents=True,exist_ok=True)
        im.save(p,"WEBP",quality=83)
        a.update(src="/"+str(p.relative_to(ROOT)),width=w,height=h,remote=False)
        print("IMAGE",a["slug"],w,h,p.stat().st_size)
    except Exception as ex:
        raise RuntimeError("Image download failed") from ex
    lic=a["license"]
    licurl=a["verified_license_url"]
    a["credit"]=e(a["alt"])+'. <a href="https://commons.wikimedia.org/wiki/File:'+q+'">'+e(a["author"])+' / Wikimedia Commons</a> · <a href="'+licurl+'">'+("Government Open Data License – India" if lic=="godl" else "US federal government public domain")+'</a>. Resized for display; card thumbnails may be cropped.'
def photo(a,lazy):
    dims=' width="'+str(a["width"])+'" height="'+str(a["height"])+'"' if a["height"] else ''
    fallback=' onerror="this.onerror=null;this.src=\''+a["original"]+'\'"' if a["remote"] else ''
    return '<img src="'+e(a["src"])+'"'+dims+' alt="'+e(a["alt"])+'" decoding="async" loading="'+("lazy" if lazy else "eager")+'"'+('' if lazy else ' fetchpriority="high"')+fallback+'>'
for a in DATA:
    u=url(a);t=e(a["title"]);d=a["desc"];c=cat(a);im=a["src"] if a["remote"] else SITE+a["src"]
    article={"@context":"https://schema.org","@type":"NewsArticle" if a["cat"]=="News" else "Article","headline":a["title"],"description":d,"image":[im],"mainEntityOfPage":{"@type":"WebPage","@id":u},"author":{"@type":"Organization","name":"Rajkot.blog Editorial Team","url":SITE+"/about/"},"publisher":{"@type":"Organization","name":"Rajkot.blog","@id":SITE+"/#organization","logo":{"@type":"ImageObject","url":SITE+"/assets/rajkot-publisher-logo.svg"}},"articleSection":a["cat"],"inLanguage":"en","datePublished":DATE,"dateModified":DATE}
    bread={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":SITE+"/"},{"@type":"ListItem","position":2,"name":a["cat"],"item":SITE+c},{"@type":"ListItem","position":3,"name":a["title"],"item":u}]}
    head='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+t+' | Rajkot.blog</title><link rel="canonical" href="'+u+'"><link rel="icon" href="/assets/rajkot-icon.svg">'
    head+=meta("description",d)+meta("robots","index,follow,max-image-preview:large")
    for k,v in {"og:type":"article","og:title":a["title"],"og:description":d,"og:url":u,"og:image":im,"og:image:alt":a["alt"],"og:site_name":"Rajkot.blog","article:published_time":DATE,"article:section":a["cat"]}.items():head+=meta(k,v,True)
    for k,v in {"twitter:card":"summary_large_image","twitter:title":a["title"],"twitter:description":d,"twitter:image":im,"twitter:image:alt":a["alt"]}.items():head+=meta(k,v)
    head+=schema(article)+schema(bread)+style+'<script id="rajkot-analytics" src="/assets/analytics-consent.js" defer></script></head>'
    body='<body><header><a href="/"><img src="/assets/rajkot-logo.svg" alt="Rajkot.blog" width="440" height="88"></a><a href="'+c+'">'+a["cat"]+'</a><a href="/articles/">All articles</a></header><main><nav class="meta" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="'+c+'">'+a["cat"]+'</a></nav><h1>'+t+'</h1><p class="meta"><a href="/about/">Rajkot.blog Editorial Team</a> · <time datetime="'+DATE+'">'+DISPLAY+'</time> · '+a["cat"]+'</p><figure>'+photo(a,False)+'<figcaption>'+a["credit"]+'</figcaption></figure>'+a["body"]+'</main><footer>© Rajkot.blog · <a href="/editorial-policy/">Editorial policy</a> · <a href="/contact/">Contact and corrections</a></footer></body></html>'
    write("articles/"+a["slug"]+".html",head+body)
    print("ARTICLE",a["slug"],len(re.sub(r"<[^>]+>"," ",a["body"]).split()))
# Add distinct contextual inbound links, including links to the other new pages.
for a in DATA:
    p="articles/"+a["related"]+".html";s=read(p)
    if ('href="/articles/'+a["slug"]+'"') in s:continue
    link='<p class="related">For related information, see <a href="/articles/'+a["slug"]+'">'+e(a["title"])+'</a>.</p>'
    if "</main>" not in s:raise ValueError("missing main "+p)
    write(p,s.replace("</main>",link+"</main>",1))
def card(a,home=False):
    cls="story-card" if home else "card";art="story-art" if home else "image";content="story-content" if home else "cardbody";m="story-meta" if home else "meta";tag="h3" if home else "h2";badge='<span class="pill">'+a["cat"]+'</span>' if home else '<b>'+a["cat"]+'</b>'
    link="/articles/"+a["slug"]
    return '<article class="'+cls+'"><a class="'+art+'" href="'+link+'">'+photo(a,True)+'</a><div class="'+content+'"><div class="'+m+'">'+badge+' · <time datetime="'+DATE+'">'+DISPLAY+'</time></div><'+tag+'><a href="'+link+'">'+e(a["title"])+'</a></'+tag+'><p>'+e(a["desc"])+'</p><p class="image-credit" style="font-size:11px;color:#647487">'+a["credit"]+'</p></div></article>'
R=re.compile(r'<article class="(?:story-card|card)">[\s\S]*?</article>')
def lazy(s,first):
    return re.sub(r'<img\b[^>]*>',lambda m:re.sub(r' (?:loading|fetchpriority)="[^"]*"','',m.group())[:-1]+(' loading="eager" fetchpriority="high">' if first else ' loading="lazy">'),s)
def replace(s,cards,first=True):
    ms=list(R.finditer(s))
    if not ms:raise ValueError("no existing cards")
    return s[:ms[0].start()]+"\n".join(lazy(c,first and i==0) for i,c in enumerate(cards))+s[ms[-1].end():]
def pag(base,items):
    p=ROOT/base
    paths=[base+"index.html"]+sorted((str(x.relative_to(ROOT)) for x in (p/"page").glob("*/index.html")),key=lambda x:int(x.split("/")[-2]))
    allcards=[card(a) for a in items]+[c for x in paths for c in R.findall(read(x))]
    keys=[re.search(r'href="([^"]+)"',c).group(1) for c in allcards]
    assert len(keys)==len(set(keys)),base
    assert (len(allcards)+23)//24==len(paths),(base,len(allcards),len(paths))
    for i,x in enumerate(paths):
        a=allcards[i*24:(i+1)*24]
        s=replace(read(x),a)
        s=re.sub(r"Showing \d+–\d+ of \d+ articles",f"Showing {i*24+1}–{i*24+len(a)} of {len(allcards)} articles",s)
        write(x,s)
    print("ARCHIVE",base,len(allcards))
pag("articles/",DATA)
for c in ("News",):
    pag("articles/category/"+c.lower()+"/",[a for a in DATA if a["cat"]==c])
s=read("index.html");write("index.html",replace(s,([card(a,True) for a in DATA]+R.findall(s))[:18],False))
xml=xml.replace("</urlset>","\n".join('<url><loc>'+url(a)+'</loc><lastmod>'+DATE+'</lastmod></url>' for a in DATA)+"\n</urlset>")
locs=re.findall(r"<loc>(.*?)</loc>",xml)
assert len(locs)==len(set(locs))
write("sitemap.xml",xml)
print("SITEMAP",len(locs))

# Retry with distinct workshop photograph.
