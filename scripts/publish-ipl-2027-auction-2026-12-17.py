#!/usr/bin/env python3
import json,re,html,hashlib,io
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request,urlopen
from PIL import Image,ImageOps,ImageDraw,ImageFont
ROOT=Path.cwd()
DATA=json.loads((ROOT/"scripts/ipl-2027-auction-news-2026-12-17.json").read_text())
assert len(DATA)==1 and len({a["slug"] for a in DATA})==1
SITE="https://rajkot.blog"
DATE="2026-12-17"
DISPLAY="17 December 2026"
def read(p):return (ROOT/p).read_text(encoding="utf-8")
def write(p,s):
    f=ROOT/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s,encoding="utf-8")
def e(s):return html.escape(str(s),quote=True)
def url(a):return SITE+"/articles/"+a["slug"]
def cat(a):return "/articles/category/"+a["cat"].lower().replace(" ","-")+"/"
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
def plain(x):return html.unescape(re.sub(r"<[^>]+>","",x))
def font(size,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
def wrap(draw,text,ft,maxw):
    lines=[];line=""
    for word in text.split():
        candidate=(line+" "+word).strip()
        if draw.textlength(candidate,font=ft)>maxw and line:
            lines.append(line);line=word
        else:line=candidate
    if line:lines.append(line)
    return lines
def render_diagram(a):
    # Original editorial artwork: a readable worked-example or process diagram, not a stock photo.
    palette={"Business":("#0e3444","#007b79"),"Education":("#202f56","#6653a6"),"Food":("#4a3024","#ac532b"),"City Guide":("#233c35","#397d58")}
    navy,accent=palette[a["cat"]]
    im=Image.new("RGB",(1200,720),"#f6f2e9");d=ImageDraw.Draw(im)
    d.rectangle((0,0,1200,290),fill=navy)
    d.rectangle((64,52,72,101),fill="#f4b66a")
    d.text((92,54),a["cat"].upper()+"  /  RAJKOT.BLOG",font=font(24,True),fill="#f4e6cf")
    tf=font(57,True);lines=wrap(d,a["short"],tf,1070)
    if len(lines)>2:tf=font(45,True);lines=wrap(d,a["short"],tf,1070)
    for i,l in enumerate(lines):d.text((64,120+i*64),l,font=tf,fill="white")
    labels=a["visual"]
    assert len(labels)==3,(a["slug"],labels)
    for i,label in enumerate(labels):
        x=54+i*382
        d.rounded_rectangle((x,335,x+350,603),radius=24,fill="white",outline="#d7d8d2",width=2)
        d.ellipse((x+24,359,x+76,411),fill=accent)
        d.text((x+50,385),str(i+1),font=font(26,True),fill="white",anchor="mm")
        ft=font(32,True);ll=wrap(d,label,ft,300)
        if len(ll)>4:ft=font(25,True);ll=wrap(d,label,ft,300)
        assert len(ll)<=5,(a["slug"],label)
        for j,l in enumerate(ll):d.text((x+25,435+j*36),l,font=ft,fill=navy)
    d.text((64,645),"EDITORIAL GUIDE   •   Illustrative example / process",font=font(22),fill="#53615b")
    a["alt"]=a["short"]+" infographic: "+"; ".join(labels)
    a["credit"]="Original Rajkot.blog editorial diagram. Illustrative example or process, not a photograph."
    return im
def get_photo(a):
    n=a["photo"].replace(" ","_");q=quote(n)
    if any(n in x or q in x for x in existing):raise ValueError("image already used "+n)
    params={"action":"query","format":"json","formatversion":"2","prop":"imageinfo","iiprop":"url|size|extmetadata","iiurlwidth":"1280","titles":"File:"+a["photo"]}
    with urlopen(Request("https://commons.wikimedia.org/w/api.php?"+urlencode(params),headers={"User-Agent":"RajkotBlogEditorial/1.0 (https://rajkot.blog/contact/)"}),timeout=25) as r:
        page=json.load(r)["query"]["pages"][0]
    info=page["imageinfo"][0];md=info["extmetadata"]
    value=lambda k:md.get(k,{}).get("value","")
    licenseurl=value("LicenseUrl").replace("http://","https://",1)
    if not licenseurl.startswith(("https://creativecommons.org/licenses/by/","https://creativecommons.org/licenses/by-sa/","https://creativecommons.org/publicdomain/")):raise ValueError("unverified license "+licenseurl)
    author=plain(value("Artist")).strip()
    if a["photo"]=="António Costa, Narendra Modi, and Ursula von der Leyen in India - 2026.jpg":author="© European Union, 2026; Frédéric Sierakowski / EC – Audiovisual Service"
    if not author and "publicdomain" not in licenseurl:raise ValueError("no author")
    source=info["descriptionurl"]
    assert urlsplit(source).hostname=="commons.wikimedia.org"
    thumb=info.get("thumburl",info["url"])
    assert urlsplit(thumb).hostname in ("thumb.wikimedia.org","upload.wikimedia.org")
    try:b=fetch(thumb)
    except Exception:b=fetch(info["url"])
    im=ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert("RGB")
    if im.width<600 or im.height<360:raise ValueError("low resolution")
    im.thumbnail((1280,1600),Image.Resampling.LANCZOS)
    a["credit"]=e(a["alt"])+'. <a href="'+e(source)+'">'+e(author or "Wikimedia Commons")+' / Wikimedia Commons</a> · <a href="'+e(licenseurl)+'">'+e(plain(value("LicenseShortName")))+'</a>. Resized; thumbnails may be cropped.'
    return im
for a in DATA:
    if url(a)+"</loc>" in xml or (ROOT/("articles/"+a["slug"]+".html")).exists():raise ValueError("duplicate "+a["slug"])
    if a["cat"]=="Food":
        a["body"]+='<p class="notice">Home recipe variation; timings and yield depend on equipment and ingredients. See <a href="https://stg-old.fssai.gov.in/book-details.php?bkid=348">FSSAI home food-safety guidance</a> for safe preparation and storage.</p>'
    if a["cat"]=="Travel":
        a["body"]+='<p class="notice">Desk-researched visitor guide. No firsthand visit, live booking or route measurement; verify current access and actual charges before departure.</p>'
    if a["kind"]=="photo":im=get_photo(a)
    else:im=render_diagram(a)
    w,h=im.size
    p=ROOT/"assets"/"editorial-2026-12"/(a["slug"]+".webp");p.parent.mkdir(parents=True,exist_ok=True)
    im.save(p,"WEBP",quality=84,method=4)
    a.update(src="/"+str(p.relative_to(ROOT)),width=w,height=h,remote=False)
    print("IMAGE",a["slug"],a["kind"],w,h,p.stat().st_size)
    a["body"]+='<p class="related">Continue with our <a href="/articles/'+a["related"]+'">related sports coverage</a> for additional context.</p>'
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
# Contextual inbound links grouped by related article; avoid dozens of direct main children.
groups={}
for a in DATA:groups.setdefault(a["related"],[]).append(a)
for related,items in groups.items():
    p="articles/"+related+".html";s=read(p)
    links=[a for a in items if ('href="/articles/'+a["slug"]+'"') not in s]
    if not links:continue
    block='<aside class="related" aria-label="Related national news"><p><strong>Related national news</strong></p><ul>'+''.join('<li><a href="/articles/'+a["slug"]+'">'+e(a["title"])+'</a></li>' for a in links)+'</ul></aside>'
    if "</main>" not in s:raise ValueError("missing main "+p)
    write(p,s.replace("</main>",block+"</main>",1))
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
new_routes=[]
def pag(base,items):
    p=ROOT/base
    paths=[base+"index.html"]+sorted((str(x.relative_to(ROOT)) for x in (p/"page").glob("*/index.html")),key=lambda x:int(x.split("/")[-2]))
    allcards=[card(a) for a in items]+[c for x in paths for c in R.findall(read(x))]
    keys=[re.search(r'href="([^"]+)"',c).group(1) for c in allcards]
    assert len(keys)==len(set(keys)),base
    total=(len(allcards)+23)//24
    assert total>=len(paths)
    template=read(paths[0])
    def route(n):return "/"+base+("page/"+str(n)+"/" if n>1 else "")
    def nav(n):
        return '<nav class="pagination" aria-label="Article pages">'+('<a href="'+route(n-1)+'" rel="prev">← Previous</a>' if n>1 else '')+''.join('<span aria-current="page">'+str(i)+'</span>' if i==n else '<a href="'+route(i)+'" aria-label="Page '+str(i)+'">'+str(i)+'</a>' for i in range(1,total+1))+('<a href="'+route(n+1)+'" rel="next">Next →</a>' if n<total else '')+'</nav>'
    def clone(n):
        # Only edit title/description metadata, collection schema, canonical and heading.
        s=template
        oldtitle=html.unescape(re.search(r'<h1 id="category-heading">([^<]+)</h1>',s).group(1))
        olddesc=html.unescape(re.search(r'<p id="category-description">([^<]+)</p>',s).group(1))
        title=oldtitle+" — Page "+str(n);desc=olddesc+" Page "+str(n)+"."
        s=re.sub(r'<title>[\s\S]*?</title>',lambda m:"<title>"+e(title)+" | Rajkot.blog</title>",s,count=1)
        for k,v in {"description":desc,"og:title":title,"og:description":desc,"og:url":SITE+route(n),"twitter:title":title,"twitter:description":desc}.items():
            s=re.sub(r'<meta (?:name|property)="'+re.escape(k)+r'" content="[^"]*">',lambda m:meta(k,v,k.startswith("og:")),s,count=1)
        s=re.sub(r'<link rel="canonical" href="[^"]+">',lambda m:'<link rel="canonical" href="'+SITE+route(n)+'">',s,count=1)
        def sc(m):
            a=json.loads(m.group(1))
            if a.get("@type")=="CollectionPage":a.update(name=title,url=SITE+route(n))
            return schema(a)
        s=re.sub(r'<script type="application/ld\+json">([\s\S]*?)</script>',sc,s)
        s=re.sub(r'<h1 id="category-heading">[^<]+</h1>',lambda m:'<h1 id="category-heading">'+e(title)+'</h1>',s,count=1)
        s=re.sub(r'<p id="category-description">[^<]+</p>',lambda m:'<p id="category-description">'+e(desc)+'</p>',s,count=1)
        return s
    for i in range(total):
        n=i+1
        if i<len(paths):x=paths[i];s=read(x)
        else:x=route(n).lstrip("/")+"index.html";s=clone(n);new_routes.append(SITE+route(n))
        a=allcards[i*24:(i+1)*24]
        s=replace(s,a)
        s=re.sub(r"Showing \d+–\d+ of \d+ articles",f"Showing {i*24+1}–{i*24+len(a)} of {len(allcards)} articles",s)
        s=re.sub(r'<nav class="pagination"[\s\S]*?</nav>',lambda m:nav(n),s,count=1)
        write(x,s)
    print("ARCHIVE",base,len(allcards),total)
# Prepend only the latest section and full archive, preserving curated content.
s=read("articles/index.html")
m=re.search(r'<article class="card">',s)
assert m
write("articles/index.html",s[:m.start()]+"\n".join(card(a) for a in DATA)+"\n"+s[m.start():])
s=read("index.html")
m=re.search(r'<article class="story-card">',s)
assert m
write("index.html",s[:m.start()]+"\n".join(card(a,True) for a in DATA)+"\n"+s[m.start():])
xml=xml.replace("</urlset>","\n".join('<url><loc>'+url(a)+'</loc><lastmod>'+DATE+'</lastmod></url>' for a in DATA)+"\n"+"\n".join('<url><loc>'+u+'</loc><lastmod>'+DATE+'</lastmod></url>' for u in new_routes)+"\n</urlset>")
locs=re.findall(r"<loc>(.*?)</loc>",xml)
assert len(locs)==len(set(locs))
write("sitemap.xml",xml)
print("SITEMAP",len(locs))

# Retry with distinct workshop photograph.

# Expanded practical sections after initial editorial gate.

# Rebuild archive and update latest-news pointers using the repository contract.
import subprocess
subprocess.run(["node","scripts/rebuild-article-index.cjs"],check=True)
