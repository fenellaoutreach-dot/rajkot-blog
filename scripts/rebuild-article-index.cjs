// Rebuild static archive after prepending new cards and adding article sitemap URLs.
// Run from repo root: node scripts/rebuild-article-index.cjs
const fs=require("node:fs"),path=require("node:path");
function rebuild(home,list,archives,map,date){
 const base="https://rajkot.blog", max=24, limit=12;
 const topics={news:"Rajkot News",travel:"Rajkot Travel Guides",food:"Rajkot Food & Cafés",education:"Rajkot Education Guides",business:"Rajkot Business Guides",culture:"Rajkot Culture","city-guide":"Rajkot City Guides"};
 const descriptions={"all": "Browse Rajkot local reporting, news, travel, food, education and business guides. Find practical planning tips and useful information for readers in Gujarat.", "news": "Follow Rajkot, Gujarat and India news with clear explanations of local events, public announcements, business developments and what they mean for readers.", "travel": "Explore destinations from Rajkot across Gujarat and India with route plans, transport choices, travel budgets, things to see and practical visitor advice.", "food": "Discover Rajkot food, Kathiyawadi and Gujarati dishes, local cafés, shopping for snacks, and practical recipes and dining tips for your next meal.", "education": "Explore Rajkot and India education guides for students and families, including admissions, scholarships, examinations, skills and career planning.", "business": "Explore Rajkot and India business guides on registrations, small business operations, selling, compliance, payments and practical tools for entrepreneurs.", "culture": "Discover Rajkot and Gujarat culture, heritage, festivals and places to visit, with practical information for planning meaningful local experiences.", "city-guide": "Find practical Rajkot city guides covering public services, local shopping, transport, applications and useful everyday information for residents."};
 const seoDescription=(k,n)=>{let d=(n>1?"Page "+n+": ":"")+descriptions[k];if(d.length>159)d=d.replace("practical ","").replace("local ","");return d;};
 const esc=s=>s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/"/g,"&quot;");
 const cards=s=>[...s.matchAll(/<article class="card">[\s\S]*?<\/article>/g)].map(m=>m[0]);
 const href=c=>c.match(/href="(\/articles\/[a-z0-9-]+)"/)?.[1];
 const cat=c=>{const k=(c.match(/<div class="meta"><b>(.*?)<\/b>/)?.[1]||"").toLowerCase();return k==="local news"||/^news(?:\s|$)/.test(k)?"news":k==="city guide"?"city-guide":k};
 const lazy=c=>c.replace(/<img\b[^>]*>/gi,m=>m.replace(/\s(?:loading|fetchpriority)=(["'])[^"']*\1/gi,"").replace(/>$/, ' loading="lazy">'));
 const unique=new Map();for(const c of [list,...archives].flatMap(cards)){const p=href(c);if(!p)throw Error("Unrecognized card");if(!unique.has(p))unique.set(p,lazy(c));}
 const all=[...unique.values()];
 const urls=[...map.matchAll(/<loc>(.*?)<\/loc>/g)].map(m=>m[1]);
 const articleUrls=urls.filter(u=>/^https:\/\/rajkot\.blog\/articles\/[a-z0-9-]+$/.test(u));
 if(all.length!==articleUrls.length||articleUrls.some(u=>!unique.has(u.slice(base.length))))throw Error("Article inventory mismatch: "+all.length+" vs "+articleUrls.length);
 if(all.some(c=>!topics[cat(c)]))throw Error("Unexpected category");
 const categoryPath=k=>"/articles/category/"+k+"/";
 const route=(k,n)=>k==="all"?(n===1?"/articles/":"/articles/page/"+n+"/"):(n===1?categoryPath(k):categoryPath(k)+"page/"+n+"/");
 const pageFile=p=>p.slice(1)+"index.html";
 const entries={};const archiveRoutes=[];
 const updateLinks=s=>s.replace(/href="\/articles\/#(news|travel|food|education|business|culture|city-guide)"/g,(_,k)=>`href="${categoryPath(k)}"`);
 const pagination=(k,n,total)=>`<nav class="pagination" aria-label="Article pages">${n>1?`<a href="${route(k,n-1)}" rel="prev">← Previous</a>`:""}${Array.from({length:total},(_,i)=>i+1).map(i=>i===n?`<span aria-current="page">${i}</span>`:`<a href="${route(k,i)}" aria-label="Page ${i}">${i}</a>`).join("")}${n<total?`<a href="${route(k,n+1)}" rel="next">Next →</a>`:""}</nav>`;
 const css='<style id="pagination-layout">.grid{margin-bottom:24px}.pagination{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:0 0 48px}.pagination a,.pagination span{display:inline-flex;align-items:center;justify-content:center;min-height:42px;min-width:42px;padding:8px 12px;border:1px solid #d9e3eb;border-radius:8px;background:white;font-weight:750}.pagination span{background:#173e57;color:white}.pagination a:hover{color:#b64c25;border-color:#b64c25}</style>';
 let template=updateLinks(list).replace(/<script id="category-filter">[\s\S]*?<\/script>/,"").replace(/<script id="legacy-category-routing">[\s\S]*?<\/script>/,"").replace(/<style id="pagination-layout">[\s\S]*?<\/style>/,"").replace(/<nav class="pagination"[\s\S]*?<\/nav>/,"");
 const gridStart=template.indexOf('<div class="grid">')+'<div class="grid">'.length;
 const lastCard=template.lastIndexOf("</article>")+"</article>".length;
 if(gridStart<18||lastCard<=gridStart)throw Error("Listing template invalid");
 const prefix=template.slice(0,gridStart),suffix=template.slice(lastCard);
 const setMeta=(s,key,value)=>s.replace(new RegExp('(<meta (?:property|name)="'+key.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")+'" content=")[^"]*(")','g'),(_,a,b)=>a+esc(value)+b);
 function page(k,n,group){
  const total=Math.ceil(group.length/max),p=route(k,n),u=base+p,heading=(k==="all"?"Latest News & Articles":topics[k])+(n>1?" — Page "+n:""),description=seoDescription(k,n);
  let head=prefix.replace(/<title>[\s\S]*?<\/title>/,`<title>${esc(heading)} | Rajkot.blog</title>`).replace(/<link rel="canonical" href="[^"]*">/,`<link rel="canonical" href="${u}">`).replace(/<h1 id="category-heading">[\s\S]*?<\/h1>/,`<h1 id="category-heading">${esc(heading)}</h1>`).replace(/<p id="category-description">[\s\S]*?<\/p>/,`<p id="category-description">${esc(description)}</p>`).replace(/<p id="category-count"[^>]*>[\s\S]*?<\/p>/,`<p id="category-count" class="category-count">Showing ${(n-1)*max+1}–${Math.min(n*max,group.length)} of ${group.length} articles</p>`).replace(/<p id="category-empty"[^>]*>[\s\S]*?<\/p>/,"").replace(/\saria-current="page"/g,"").replace(`data-category="${k}"`,`data-category="${k}" aria-current="page"`).replace("</head>",css+"</head>");
  for(const key of ["description","og:description","twitter:description"])head=setMeta(head,key,description);
  for(const key of ["og:title","twitter:title"])head=setMeta(head,key,heading);
  head=setMeta(head,"og:url",u);
  head=head.replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>/,`<script type="application/ld+json">${JSON.stringify({"@context":"https://schema.org","@type":"CollectionPage",name:heading,url:u,isPartOf:{"@type":"WebSite",name:"Rajkot.blog",url:base+"/"},inLanguage:"en"})}</script>`);
  const shown=group.slice((n-1)*max,n*max);
  // Listing hero is text; the first card is the likely image LCP on desktop.
  if(shown[0])shown[0]=shown[0].replace(/<img\b[^>]*>/i,m=>m.replace('loading="lazy"','loading="eager" fetchpriority="high"'));
  let tail=suffix.replace(/^(\s*<\/div>)/,(_,a)=>a+pagination(k,n,total));
  if(k==="all"&&n===1)tail=tail.replace("</body>",'<script id="legacy-category-routing">(function(){var k=location.hash.slice(1).toLowerCase();if(["news","travel","food","education","business","culture","city-guide"].includes(k))location.replace("/articles/category/"+k+"/");})();</script></body>');
  const html=head+shown.join("\n")+tail;
  if((html.match(/<article class="card">/g)||[]).length>max)throw Error("Card cap");
  if((html.match(/<h1\b/g)||[]).length!==1||!html.includes(`rel="canonical" href="${u}"`))throw Error("Page metadata");
  entries[pageFile(p)]=html;if(p!=="/articles/")archiveRoutes.push(u);
 }
 for(const k of ["all",...Object.keys(topics)]){const group=k==="all"?all:all.filter(c=>cat(c)===k);for(let n=1;n<=Math.ceil(group.length/max);n++)page(k,n,group);}
 // Homepage latest section only: leave the curated second grid unchanged.
 const marker='<div class="story-grid">',a=home.indexOf(marker)+marker.length,b=home.indexOf(marker,a),first=home.slice(a,b);
 const matches=[...first.matchAll(/<article class="story-card">[\s\S]*?<\/article>/g)];
 if(matches.length<limit)throw Error("Homepage grid missing");
 const end=a+matches[matches.length-1].index+matches[matches.length-1][0].length;
 let nh=home.slice(0,a)+matches.slice(0,limit).map(m=>lazy(m[0])).join("\n")+'\n'+home.slice(end);
 nh=updateLinks(nh);
 const news=all.find(c=>cat(c)==="news");
 if(news){const title=news.match(/<h2><a[^>]*>([\s\S]*?)<\/a><\/h2>/)?.[1];const p=href(news);if(title&&p){nh=nh.replace(/(<a id="latest-news-link" href=")[^"]*(">)[\s\S]*?<\/a>/,(_,x,y)=>x+p+y+title+" →</a>").replace(/(<a id="latest-news-shortcut" href=")[^"]*"/,(_,x)=>x+p+'"');}}
 // Point latest section to the full, crawlable archive and preserve permanent H1.
 if(!nh.includes('id="homepage-heading">Rajkot News, Travel, Food, Business &amp; Education</h1>'))throw Error("Homepage H1 contract");
 entries["index.html"]=nh;
 let sm=map.replace(/<url>\s*<loc>https:\/\/rajkot\.blog\/articles\/(?:page\/\d+\/|category\/[a-z-]+\/(?:page\/\d+\/)?)<\/loc>[\s\S]*?<\/url>\s*/g,"");
 sm=sm.replace(/(<loc>https:\/\/rajkot\.blog\/(?:articles\/)?<\/loc><lastmod>)[^<]+/g,(_,a)=>a+date);
 sm=sm.replace("</urlset>",archiveRoutes.map(u=>`<url><loc>${u}</loc><lastmod>${date}</lastmod></url>\n`).join("")+"</urlset>");
 const locs=[...sm.matchAll(/<loc>(.*?)<\/loc>/g)].map(m=>m[1]);if(new Set(locs).size!==locs.length)throw Error("Duplicate sitemap URLs");
 entries["sitemap.xml"]=sm;
 return {entries,articles:all.length,archiveRoutes,homeCards:matches.length,listingCards:cards(list).length,sitemap:locs.length};
}
const read=p=>fs.readFileSync(p,"utf8");
const root="articles/page";
const archives=fs.existsSync(root)?fs.readdirSync(root).filter(x=>/^\d+$/.test(x)).sort((a,b)=>Number(a)-Number(b)).map(n=>read(root+"/"+n+"/index.html")):[];
const date=new Date().toLocaleDateString("en-CA",{timeZone:"Asia/Karachi"});
const result=rebuild(read("index.html"),read("articles/index.html"),archives,read("sitemap.xml"),date);
for(const [p,s] of Object.entries(result.entries)){fs.mkdirSync(path.dirname(p),{recursive:true});fs.writeFileSync(p,s)}
console.log("Rebuilt "+result.articles+" articles and "+result.archiveRoutes.length+" archive routes.");
