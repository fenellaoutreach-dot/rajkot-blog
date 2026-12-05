"""Repository-wide triage, not a Google score or a human quality verdict."""
import re, json, csv, os
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
from collections import Counter, defaultdict
import xml.etree.ElementTree as ET
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.main=False; self.skip=[]; self.parts=[]; self.sources=set(); self.headings=[]; self.h=None; self.hparts=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=='main': self.main=True
        if not self.main: return
        if tag in ('figure','aside','script','style','nav'): self.skip.append(tag)
        if self.skip: return
        if tag in ('h1','h2'): self.h=tag; self.hparts=[]
        if tag=='a':
            u=urlsplit(a.get('href',''))
            if u.scheme in ('https','http') and u.hostname and u.hostname not in ('rajkot.blog','www.rajkot.blog','commons.wikimedia.org','creativecommons.org'):
                self.sources.add(u.hostname)
    def handle_endtag(self,tag):
        if self.skip:
            if tag==self.skip[-1]: self.skip.pop()
            return
        if tag==self.h: self.headings.append(' '.join(self.hparts)); self.h=None
        if tag=='main': self.main=False
    def handle_data(self,d):
        if self.main and not self.skip:
            self.parts.append(d)
            if self.h: self.hparts.append(d)
def norm(s): return re.sub(r'\s+',' ',s).strip().lower()
urls=[x.text for x in ET.parse('sitemap.xml').getroot().findall('.//{*}loc') if re.fullmatch(r'https://rajkot\.blog/articles/[a-z0-9-]+',x.text or '')]
rows=[]; fingerprints=defaultdict(list); shingles={}
for u in urls:
    slug=u.rsplit('/',1)[1]; p=Path('articles')/(slug+'.html')
    if not p.is_file(): raise SystemExit('Missing article: '+slug)
    page=Page(); page.feed(p.read_text(encoding='utf-8'))
    body=norm(' '.join(page.parts)); words=re.findall(r"\b[\w’-]+\b",body)
    if not words: raise SystemExit('No main content extracted: '+slug)
    flags=[]
    if len(words)<350: flags.append('short: inspect intent, not an automatic failure')
    if not page.sources: flags.append('no external source domain in main content')
    if len(page.headings)<2: flags.append('limited headings: inspect structure')
    if re.search(r'not (?:independently )?(?:confirmed|verified)|no current (?:tariff|fee|price)',body): flags.append('unconfirmed detail: check whether central to intent')
    fingerprints[body].append(slug)
    shingles[slug]=set(tuple(words[i:i+5]) for i in range(max(0,len(words)-4)))
    rows.append({'slug':slug,'words':len(words),'source_domains':len(page.sources),'headings':len(page.headings),'review_signals':'; '.join(flags)})
pairs=[]
for i,a in enumerate(rows):
    sa=shingles[a['slug']]
    for b in rows[i+1:]:
        sb=shingles[b['slug']]
        sim=len(sa&sb)/max(1,len(sa|sb))
        if sim>=.25: pairs.append((round(sim,3),a['slug'],b['slug']))
pairs.sort(reverse=True)
duplicates=[v for v in fingerprints.values() if len(v)>1]
out=Path('/tmp/rajkot-content-audit');out.mkdir(exist_ok=True)
with (out/'inventory.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary={'articles':len(rows),'under_350_words':sum(r['words']<350 for r in rows),'no_source_domains':sum(r['source_domains']==0 for r in rows),'flagged_for_review':sum(bool(r['review_signals']) for r in rows),'exact_duplicate_groups':duplicates,'similarity_pairs':pairs}
(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
for row in sorted(rows,key=lambda r:(not bool(r['review_signals']),r['words'])):
    if row['review_signals']: print('REVIEW',json.dumps(row,ensure_ascii=True))
if os.environ.get('GITHUB_STEP_SUMMARY'):
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
        f.write('## Content quality triage — automated, not a Google verdict\n\n')
        for k in ('articles','under_350_words','no_source_domains','flagged_for_review'): f.write(f'- {k}: {summary[k]}\n')
        f.write('\nExact duplicate groups: '+str(len(duplicates))+'; similarity pairs: '+str(len(pairs))+'\n\n')
        f.write('Full page-level inventory in job artifact. Human review must assess intent and factual accuracy.\n')
