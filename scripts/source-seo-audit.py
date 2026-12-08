"""Audit the repository's actual HTML links, incoming links, social metadata and DOM breadth.
Read-only diagnostic. It does not infer live HTTP results or invent social accounts.
"""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, unquote
from collections import defaultdict
import xml.etree.ElementTree as ET
import json, os
ROOT = Path.cwd()
BASE = "https://rajkot.blog"
urls = [x.text for x in ET.parse("sitemap.xml").getroot().findall(".//{*}loc")]
def source(u):
    p=unquote(urlsplit(u).path).strip("/")
    for name in ([p+"/index.html",p+".html",p] if p else ["index.html"]):
        f=ROOT/name
        if f.is_file() and f.resolve().is_relative_to(ROOT): return f
    return None
void=set("area base br col embed hr img input link meta param source track wbr".split())
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links=set(); self.meta={}; self.images=[]; self.stack=[]; self.maxwidth=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if self.stack:
            self.stack[-1][1]+=1
            self.maxwidth=max(self.maxwidth,self.stack[-1][1])
        if tag not in void: self.stack.append([tag,0])
        if tag=="a" and a.get("href") and "nofollow" not in (a.get("rel") or "").lower().split(): self.links.add(a["href"])
        if tag=="meta": self.meta[a.get("name") or a.get("property")]=a.get("content")
        if tag=="img": self.images.append(a)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                del self.stack[i:];break
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in void:self.handle_endtag(tag)
incoming=defaultdict(set)
missing=[]; social=[]; optional=[]; wide=[]; eager=[]; noalt=[]; missing_sources=[]
byfile={source(u):u for u in urls if source(u)}
for u in urls:
    p=source(u)
    if not p:
        missing_sources.append(u);continue
    page=Page();page.feed(p.read_text(encoding="utf-8"))
    for href in sorted(page.links):
        q=urlsplit(urljoin(u,href))
        if q.hostname not in ("rajkot.blog","www.rajkot.blog") or q.scheme not in ("https","http"):continue
        if q.path=="/cdn-cgi/l/email-protection":continue
        target=BASE+q.path
        f=source(target)
        if not f:missing.append([u,href])
        elif f in byfile and byfile[f]!=u:incoming[byfile[f]].add(u)
    absent=[k for k in ("twitter:card","twitter:title","twitter:description","twitter:image","twitter:image:alt") if not page.meta.get(k)]
    if absent:social.append([u,absent])
    if not (page.meta.get("twitter:site") or page.meta.get("twitter:site:id")):optional.append(u)
    if page.maxwidth>60:wide.append([u,page.maxwidth])
    photos=[im for im in page.images if im.get("src")!="/assets/rajkot-logo.svg"]
    for im in photos[1:]:
        if im.get("loading")!="lazy":eager.append([u,im.get("src")])
    for im in page.images:
        if "alt" not in im:noalt.append([u,im.get("src")])
orphans=[u for u in urls if u!=BASE+"/" and not incoming[u]]
single=[u for u in urls if u!=BASE+"/" and len(incoming[u])==1]
report={"sitemap_urls":len(urls),"missing_source_files":missing_sources,"missing_internal_source_targets":missing,"orphan_pages_source":orphans,"single_inbound_page_source":single,"missing_social_fields":social,"no_verified_x_account_tag_count":len(optional),"wide_dom_source_gt_60":wide,"later_images_not_lazy":eager,"missing_img_alt":noalt}
print(json.dumps(report,indent=2,ensure_ascii=True))
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"],"a",encoding="utf-8") as f:
        f.write("## Repository source SEO inventory\n\n")
        for k,v in report.items(): f.write("- "+k.replace("_"," ")+": "+str(len(v) if isinstance(v,list) else v)+"\n")
        f.write("\nSource-only checks; HTTP, browser viewport and third-party crawler results are separate. Missing X account attribution is informational until a real account is verified.\n")
