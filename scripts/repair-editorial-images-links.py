#!/usr/bin/env python3
"""Editorially mapped links and licensed image replacements. Fail closed on unverifiable assets."""
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, urlencode
from urllib.request import Request,urlopen
from collections import Counter
import html, importlib.util, json, re, io, hashlib, time
from PIL import Image, ImageOps
ROOT=Path.cwd()
spec=importlib.util.spec_from_file_location("guard",ROOT/"scripts/publish-guard.py")
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
LINKS=json.loads("[[\"best-places-for-kids-in-rajkot\",\"bal-bhavan-rajkot-race-course-activities-admission\",\"For structured children's classes and activities rather than a one-off outing, see\"],[\"tesla-phone-rumours-fake-launch-dates-fact-check\",\"bitcoin-price-today-nsa-quantum-cryptography-warning-december-3-2026\",\"Technology claims also affect financial news; compare the separately dated reporting and security context in\"],[\"rajkot-railway-station-passenger-guide\",\"jetalsar-junction-17-crore-redevelopment-november-2026\",\"For an archived infrastructure update concerning another junction in the region, see\"],[\"tarnetar-temple-fair-from-rajkot\",\"nilesh-pandya-rajkot-gopi-rasotsav-navratri-2026\",\"Gujarat's festival calendar also includes Navratri; for a separate Rajkot event report, read\"],[\"rajkot-rmc-shop-establishment-registration-guide\",\"rajkot-fire-noc-fire-safety-certificate-renewal\",\"Premises with applicable fire safety obligations may also need a separate process; consult\"],[\"hotels-near-rajkot-railway-station\",\"rajkot-hotel-expansion-regenta-november-2026\",\"For background on the city's hotel market, see our dated report\"],[\"rajkot-municipal-complaint-registration-status-guide\",\"rajkot-jangleshwar-demolition-bill-recovery-november-2026\",\"Municipal enforcement and cost recovery are separate from routine citizen complaints; see the archived report\"],[\"rajkot-brts-city-bus-guide\",\"rajkot-raiya-smart-city-unused-brts-infrastructure-december-2026\",\"For a separate report about the Raiya corridor, see\"],[\"rajkot-ration-card-online-application-digital-gujarat\",\"rajkot-ration-shop-relocation-ujjwala-november-2026\",\"For context on a specific ration-shop relocation decision, read the dated report\"],[\"wedding-venues-in-rajkot-planning-guide\",\"rajkot-rmc-community-hall-booking-guide\",\"If considering municipal premises rather than a private venue, compare the process in\"],[\"aadhaar-seva-kendra-rajkot-appointment-update-guide\",\"rajkot-voter-registration-voter-id-electoral-roll-guide\",\"Aadhaar and electoral registration are distinct services; for electoral records see\"],[\"aiims-rajkot-opd-appointment-online-registration\",\"rajkot-winter-health-update-november-2026\",\"For historical local health reporting, see the archived municipal figures in\"],[\"bitcoin-price-today-nsa-quantum-cryptography-warning-december-3-2026\",\"tesla-phone-rumours-fake-launch-dates-fact-check\",\"For another example of separating technology rumours from verified announcements, read\"],[\"shopping-in-rajkot-local-markets-guide\",\"uttarayan-2027-in-rajkot-kite-markets-celebration-guide\",\"For seasonal kite shopping and festival planning, see\"],[\"small-savings-emergency-fund-india-guide\",\"warren-buffett-148-kharab-inr-cash-net-worth-death\",\"For a separate discussion of the distinction between cash and estimated net worth, see\"],[\"rajkot-manufacturing-business-quality-control-guide\",\"zed-certification-rajkot-msme-subsidy-guide\",\"For a separate certification and application pathway for eligible MSMEs, read\"]]")
PICS=json.loads("[[\"ishwariya-park-rajkot-picnic-family-guide\",[\"Scenic view in Parimal Garden.jpg\",\"Arbour with fountain Parimal Garden.jpg\"],\"Illustrative public park in Ahmedabad, Gujarat, not Ishwariya Park in Rajkot.\"],[\"best-places-to-visit-near-rajkot-within-100-km\",[\"Hingolgadh heritage palace.jpg\",\"Gondal, India.jpg\"],\"Heritage scenery in Rajkot district; archival destination photograph.\"],[\"cafes-near-rajkot-bus-stand\",[\"Fresh coffee served in a glass cup on a wooden table.jpg\",\"Cup of coffee on café table.jpg\"],\"Illustrative café coffee, not a photograph of a listed Rajkot café.\"],[\"colleges-in-rajkot-admissions-guide\",[\"Christ College Building.jpg\"],\"Christ College building in Rajkot; archival photograph, not confirmation of admissions.\"],[\"pg-and-hostels-in-rajkot-for-students\",[\"Student Hostel BHU.JPG\",\"Rsuhostel.jpg\"],\"Illustrative student hostel at a different Indian university, not a Rajkot accommodation listing.\"],[\"kathiyawadi-thali-rajkot-first-timers-guide\",[\"Authentic Kathiyawadi Meal-4.JPG\",\"Gujarati Kathiyawadi Dish.JPG\"],\"Example Kathiyawadi meal, not a photograph of a named Rajkot restaurant.\"],[\"rajkot-kathiyawadi-dinner-guide-rotlo-sev-tameta\",[\"Gujarati Thali with Rotlo, Kadhi, Olo, Gol.jpg\",\"Sev tameta nu shak.jpg\",\"Sev-tomato nu shaak.jpg\"],\"Gujarati food example; illustrative dish, not a specific Rajkot restaurant.\"],[\"shopping-in-rajkot-local-markets-guide\",[\"Shopkeeper selling traditional clothes 05.jpg\",\"Market of Palanpur Gujarat.jpg\"],\"Illustrative Indian market scene, not a verified Rajkot shop.\"],[\"gst-registration-rajkot-small-business-guide\",[\"Legal Contract & Signature - Warm Tones.jpg\"],\"Illustrative paperwork and pen, not a GST application form.\"],[\"hotels-near-rajkot-railway-station\",[\"Hotel room in Gurgaon, India.jpg\",\"Cozy hotel room with warm lighting and refreshments on a small table.jpg\",\"Hotel room in Mumbai (238516872).jpg\"],\"Illustrative hotel bedroom, not a listed Rajkot hotel or current room offer.\"],[\"how-to-start-small-business-in-rajkot\",[\"A man sitting in his own shop.jpg\",\"Shop keeper.jpg\",\"Shopkeeper in his Shop (16186590710).jpg\"],\"Illustrative small retail shop; not a named Rajkot business.\"],[\"rajkot-industrial-areas-manufacturing-guide\",[\"Fab Shop VentureStudio Ahmedabad University Jul22 A7C 02100.jpg\",\"Worker operates a machine in a workshop setting.jpg\"],\"Illustrative manufacturing workshop, not a verified Rajkot industrial estate.\"],[\"jetalsar-junction-17-crore-redevelopment-november-2026\",[\"Jetalsar railway station IMG 20200125 154139 01.jpg\",\"Jetalsar railway station IMG 20200125 154139 02.jpg\",\"Jetalsar railway station IMG 20200125 154139 04.jpg\"],\"Jetalsar railway station in January 2020; archival photograph, not the 2026 redevelopment.\"],[\"mahatma-gandhi-museum-rajkot-visitor-guide-2026\",[\"Mahatma Gandhi Museum, Rajkot.jpg\",\"Alfred High School Rajkot.jpg\"],\"Mahatma Gandhi Museum (former Alfred High School), Rajkot; archival photograph.\"],[\"watson-museum-rajkot-history-visitor-guide\",[\"Rajkot Watson Museum.jpg\",\"Watson Museum.jpg\",\"Top Floor Watson Museum.jpg\"],\"Watson Museum in Rajkot; archival photograph.\"],[\"rajkot-marriage-certificate-online-registration-guide\",[\"Indian weddings.jpg\",\"Indian marriage in India.jpg\"],\"Illustrative Indian wedding; not an RMC registration appointment.\"],[\"rajkot-rmc-community-hall-booking-guide\",[\"Meeting cum banquet hall in Darbhanga, Bihar.jpg\",\"Mutholathauditorium interior 01.jpg\"],\"Illustrative event hall elsewhere in India, not a Rajkot municipal hall.\"],[\"rajkot-municipal-complaint-registration-status-guide\",[\"Rajkot - Aji River Overview.jpg\",\"Aji River Basin.jpg\"],\"Archival urban landscape in Rajkot, not a photograph of a particular complaint or incident.\"],[\"rajkot-museum-opening-days-visitor-planner\",[\"Ground floor Watson Museum.jpg\",\"Top Floor Watson Museum.jpg\"],\"Interior of Watson Museum, Rajkot; photograph does not establish current opening hours.\"],[\"rajkot-junction-rail-parcel-booking\",[\"Palakollu Railway Station Parcel Office.jpg\",\"Luggage and Passenger coach of Indian train.jpg\",\"Vasco bound Amaravthi Express Parcel van.jpg\"],\"Illustrative Indian railway parcel facility or equipment, not the Rajkot parcel office.\"],[\"rajkot-junction-train-food-delivery-irctc\",[\"Amul stall at Rajkot railway station IMG 20200125 182033.jpg\"],\"Amul stall at Rajkot railway station in January 2020; not a guarantee of current vendors or e-catering availability.\"],[\"rajkot-rmc-property-tax-name-transfer-guide\",[\"Atlantis .jpg\",\"High street - Rajkot.png\"],\"Residential building in Rajkot; archival photograph, not a property available for transfer.\"],[\"rajkot-rrl-student-general-bus-pass\",[\"BRT Bus - Rajkot.JPG\"],\"Archive photograph of Rajkot bus transport; not a current fare or pass offer.\"],[\"what-to-buy-from-rajkot\",[\"Bandhani Dress Material by Kutch Artesania.jpg\",\"Crape silk fabric Banarasi work bandhani saree.jpg\",\"Bandhej.JPG\"],\"Example of traditional Bandhani textiles; not a current Rajkot store or inventory.\"],[\"saurashtra-university-migration-certificate-online\",[\"Students Celebrate Himalayan University Convocation.jpg\"],\"Illustrative convocation at a different Indian university, not a Saurashtra University migration certificate.\"],[\"best-places-to-visit-in-rajkot\",[\"An inside view of 'Kaba Gandhi No Delo' - the house where M. K. Gandhi lived.jpg\",\"Kaba Gandhi No Delo - The house were Gandhiji lived during his school days.jpg\",\"Watson Museum.jpg\",\"Alfred High School Rajkot.jpg\"],\"Archival photograph of a Rajkot heritage attraction.\"]]")
before,pages,files,incoming=g.scan(ROOT)
byurl={u:f for f,u in files.items()}
texts={u:f.read_text(encoding="utf-8") for u,f in byurl.items()}
def q(x):return html.escape(str(x),quote=True)
def url(slug):return g.BASE+"/articles/"+slug
def attr(tag,k):
    p=g.parse(tag);return p.images[0].get(k,"") if p.images else ""
def photos(p):return [im for im in p.images if urlsplit(im.get("src") or "").path!="/assets/rajkot-logo.svg"]
def addlink(source,target,prefix):
    u,v=url(source),url(target)
    if u not in texts or v not in texts:raise ValueError("unknown article")
    p=g.parse(texts[u])
    if any(urljoin(u,l)==v and follow for l,follow in p.links):return
    tag='<p class="related">'+q(prefix)+' <a href="/articles/'+target+'">'+q(g.norm(pages[v].h1[0]))+'</a>.</p>\n'
    texts[u],n=re.subn(r'</main\s*>',lambda m:tag+m.group(0),texts[u],count=1,flags=re.I)
    if n!=1:raise ValueError("missing main")
    print("LINK",source,target)
for x in LINKS:addlink(*x)
# Add independently sourced alternate candidates when the initial file was already used.
for pic in PICS:
    if pic[0]=="colleges-in-rajkot-admissions-guide":pic[1]=["Marwadi University..jpg","Marwadi University.jpg"];pic[2]="Marwadi University in Rajkot; archival campus photograph, not confirmation of admission."
    if pic[0]=="rajkot-municipal-complaint-registration-status-guide":pic[1]=["Dr. Babasaheb Ambedkar chowk - Rajkot - Gujarat - DSC001.jpg","Jam Tower - Rajkot - Gujarat-DSC 0005.jpg"];pic[2]="Archival view of a Rajkot city landmark; not a specific municipal complaint."
    if pic[0]=="saurashtra-university-migration-certificate-online":pic[1]=["Ashoka University students at Convocation ceremony.jpg","BIET Graduation day.jpg"]
    if pic[0]=="best-places-to-visit-in-rajkot":pic[1].extend(["Jam Tower - Rajkot - Gujarat-DSC 0001.jpg","Jam Tower - Rajkot - Gujarat-DSC 0002.jpg"])

def read_http(u,maxbytes):
    with urlopen(Request(u,headers={"User-Agent":"RajkotBlogEditorialImageMaintenance/1.0 (https://rajkot.blog/contact/)","Accept":"*/*"}),timeout=20) as r:
        data=r.read(maxbytes+1)
        if len(data)>maxbytes:raise ValueError("oversize")
        return data
def strip(s):return g.norm(html.unescape(re.sub(r'<[^>]*>',' ',s or "")))
all_names=list(dict.fromkeys(n for _,names,_ in PICS for n in names))
api="https://commons.wikimedia.org/w/api.php?"
info={}
for i in range(0,len(all_names),35):
    params={"action":"query","format":"json","formatversion":"2","redirects":"1","prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":"1280","titles":"|".join("File:"+n for n in all_names[i:i+35]),"iiextmetadatafilter":"Artist|LicenseShortName|LicenseUrl|AttributionRequired"}
    try:
        result=json.loads(read_http(api+urlencode(params),5_000_000))
        for page in result.get("query",{}).get("pages",[]):
            if page.get("imageinfo"):info[page["title"].removeprefix("File:").replace("_"," ")]=page["imageinfo"][0]
    except Exception as e:print("IMAGE_API_ERROR",repr(e))
def used(name,u):
    key=name.replace("_"," ").casefold()
    return any(key in unquote(h).replace("_"," ").casefold() for v,h in texts.items() if g.article(v) and v!=u)
def setmeta(s,k,v):
    def one(m):
        raw=m.group(0)
        if re.search(r'\b(?:name|property)\s*=\s*["\']'+re.escape(k)+r'["\']',raw,re.I):
            return '<meta '+('property' if k.startswith("og:") else 'name')+'="'+k+'" content="'+q(v)+'">'
        return raw
    out=re.sub(r'<meta\b[^>]*>',one,s,flags=re.I)
    if k not in g.parse(out).meta:
        out=re.sub(r'</head\s*>',lambda m:'<meta '+('property' if k.startswith("og:") else 'name')+'="'+k+'" content="'+q(v)+'">\n'+m.group(0),out,count=1,flags=re.I)
    return out
def article_schema(s,newurl):
    def rec(x):
        if isinstance(x,list):
            for y in x:rec(y)
        elif isinstance(x,dict):
            ty=x.get("@type",[])
            if isinstance(ty,str):ty=[ty]
            if set(ty)&{"Article","BlogPosting","NewsArticle"}:
                x["image"]=[newurl]
                if "thumbnailUrl" in x:x["thumbnailUrl"]=newurl
            for k,v in list(x.items()):
                if k not in ("image","thumbnailUrl"):rec(v)
    def one(m):
        x=json.loads(m.group(2));rec(x)
        return m.group(1)+json.dumps(x,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")+m.group(3)
    return re.sub(r'(<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>)([\s\S]*?)(</script>)',one,s,flags=re.I)
def imgtag(src,small,w,h,alt,loading):
    return '<img src="'+q(src)+'" srcset="'+q(small)+' 480w, '+q(src)+' '+str(w)+'w" sizes="(max-width: 650px) 95vw, 850px" width="'+str(w)+'" height="'+str(h)+'" alt="'+q(alt)+'" decoding="async" loading="'+loading+'"'+(' fetchpriority="high"' if loading=="eager" else '')+'>'
def change_hero(s,old,tag,credit):
    if not old:
        f='<figure class="article-photo" style="margin:22px 0 28px">'+tag.replace('<img ','<img style="width:100%;height:auto;display:block;border-radius:12px" ',1)+'<figcaption>'+credit+'</figcaption></figure>'
        s,n=re.subn(r'</h1\s*>',lambda m:m.group(0)+f,s,count=1,flags=re.I)
        if n!=1:raise ValueError("missing H1")
        return s
    for m in re.finditer(r'<figure\b[^>]*>[\s\S]*?</figure>',s,re.I):
        f=m.group(0)
        for i in re.finditer(r'<img\b[^>]*>',f,re.I):
            if attr(i.group(0),"src")==old:
                new=f[:i.start()]+tag+f[i.end():]
                if re.search(r'<figcaption\b',new,re.I):
                    new=re.sub(r'<figcaption\b[^>]*>[\s\S]*?</figcaption>',lambda m:'<figcaption>'+credit+'</figcaption>',new,count=1,flags=re.I)
                else:new=re.sub(r'</figure>',lambda m:'<figcaption>'+credit+'</figcaption>'+m.group(0),new,count=1,flags=re.I)
                return s[:m.start()]+new+s[m.end():]
    raise ValueError("no matching hero figure")
def patch_card(s,slug,src,small,w,h,alt,credit):
    def one(m):
        card=m.group(0)
        if not re.search(r'href=["\']/articles/'+re.escape(slug)+r'["\']',card):return card
        im=re.search(r'<img\b[^>]*>',card,re.I)
        if not im:return card
        loading=attr(im.group(0),"loading") or "lazy"
        card=card[:im.start()]+imgtag(src,small,w,h,alt,loading)+card[im.end():]
        cred='<p class="image-credit" style="font-size:11px;color:#647487">'+credit+'</p>'
        pattern=r'<p\b[^>]*class=["\'][^"\']*\bimage-credit\b[^"\']*["\'][^>]*>[\s\S]*?</p>'
        if re.search(pattern,card,re.I):card=re.sub(pattern,lambda m:cred,card,count=1,flags=re.I)
        else:card=re.sub(r'</div>\s*</article>',lambda m:cred+m.group(0),card,count=1,flags=re.I)
        return card
    return re.sub(r'<article\b[^>]*class=["\'](?:story-card|card)["\'][^>]*>[\s\S]*?</article>',one,s,flags=re.I)
assetdir=ROOT/"assets"/"editorial-repair"
assetdir.mkdir(exist_ok=True,parents=True)
done=[]
for slug,names,caption in PICS:
    u=url(slug)
    if u not in texts:raise ValueError("missing "+u)
    old=photos(g.parse(texts[u]));oldsrc=old[0].get("src","") if old else ""
    # Skip an already clean article when rerun.
    if oldsrc.startswith("/assets/editorial-repair/"):continue
    for name in names:
        created=[]
        try:
            if used(name,u):raise ValueError("already referenced elsewhere")
            item=info.get(name.replace("_"," "))
            if not item:raise ValueError("Commons metadata unavailable")
            md=item.get("extmetadata",{})
            val=lambda k:md.get(k,{}).get("value","")
            lic=strip(val("LicenseShortName"));licurl=val("LicenseUrl").replace("http://","https://",1)
            if not (licurl.startswith("https://creativecommons.org/licenses/by/") or licurl.startswith("https://creativecommons.org/licenses/by-sa/") or licurl.startswith("https://creativecommons.org/publicdomain/")):raise ValueError("license not verified: "+lic)
            author=strip(val("Artist"))
            if not author and "publicdomain" not in licurl:raise ValueError("author missing")
            source=item.get("descriptionurl")
            if not source or urlsplit(source).hostname!="commons.wikimedia.org":raise ValueError("invalid credit source")
            if item.get("width",0)<800:raise ValueError("insufficient original resolution")
            thumb=item.get("thumburl") or item.get("url")
            if urlsplit(thumb).hostname not in ("upload.wikimedia.org","thumb.wikimedia.org"):
                thumb=item.get("url","")
            if urlsplit(thumb).hostname not in ("upload.wikimedia.org","thumb.wikimedia.org"):raise ValueError("unexpected image host: "+str(urlsplit(thumb).hostname))
            try:data=read_http(thumb,12_000_000)
            except Exception:
                if item.get("size",0)>18_000_000:raise
                data=read_http(item["url"],18_000_000)
            im=ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
            if im.width<800 or im.height<360:raise ValueError("insufficient image dimensions")
            # Do not stretch or crop the original. Store two optimized variants.
            stem=slug+"-"+hashlib.sha256(name.encode()).hexdigest()[:8]
            im.thumbnail((1280,1600),Image.Resampling.LANCZOS)
            if im.width<650:raise ValueError("portrait too narrow")
            w,h=im.size
            large=assetdir/(stem+".webp");small=assetdir/(stem+"-480.webp")
            im.save(large,"WEBP",quality=83,method=4);created.append(large)
            sm=im.copy();sm.thumbnail((480,1600),Image.Resampling.LANCZOS);sm.save(small,"WEBP",quality=78,method=4);created.append(small)
            if sm.width!=480:raise ValueError("unexpected thumbnail width")
            src="/"+str(large.relative_to(ROOT));ss="/"+str(small.relative_to(ROOT))
            credit=q(caption)+' <a href="'+q(source)+'">'+q(author or "Wikimedia Commons")+' / Wikimedia Commons</a> · <a href="'+q(licurl)+'">'+q(lic)+'</a>. Resized for display; card thumbnails may be cropped.'
            updated=change_hero(texts[u],oldsrc,imgtag(src,ss,w,h,caption,"eager"),credit)
            for k in ("og:image","twitter:image"):updated=setmeta(updated,k,g.BASE+src)
            for k in ("og:image:alt","twitter:image:alt"):updated=setmeta(updated,k,caption)
            updated=article_schema(updated,g.BASE+src)
            texts[u]=updated
            for v in list(texts):
                if not g.article(v):texts[v]=patch_card(texts[v],slug,src,ss,w,h,caption,credit)
            done.append(slug)
            print("IMAGE_FIXED",slug,name,lic,w,h)
            break
        except Exception as e:
            for f in created:f.unlink(missing_ok=True)
            print("IMAGE_SKIP",slug,name,repr(e))
    else:print("IMAGE_PENDING",slug)
for u,s in texts.items():
    f=byurl[u]
    if s!=f.read_text(encoding="utf-8"):f.write_text(s,encoding="utf-8")
after,*_=g.scan(ROOT)
if after-before:raise SystemExit("NEW FINDINGS "+json.dumps(sorted(after-before),ensure_ascii=False))
print("BEFORE",json.dumps(dict(Counter(x[0] for x in before)),sort_keys=True))
print("AFTER",json.dumps(dict(Counter(x[0] for x in after)),sort_keys=True))
print("IMAGES_CHANGED",len(done))
for i in sorted(after):print("REMAINING",json.dumps(i,ensure_ascii=False))
