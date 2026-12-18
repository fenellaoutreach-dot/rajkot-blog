#!/usr/bin/env python3
"""Notify IndexNow of new/changed canonical routes after verified main deployment."""
import json, pathlib, re, subprocess, sys
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from urllib.error import HTTPError
from urllib.parse import urlsplit

root=pathlib.Path.cwd()
base=sys.argv[1]
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD'],text=True).splitlines())
keys=[p for p in root.glob('*.txt') if re.fullmatch(r'[a-f0-9]{32}',p.stem) and p.read_text().strip()==p.stem]
if len(keys)!=1: raise SystemExit('Expected exactly one valid public IndexNow key.')
key=keys[0].stem
host='rajkot.blog'
location=f'https://{host}/{key}.txt'
urls=[]
for node in ET.parse(root/'sitemap.xml').getroot().findall('.//{*}loc'):
    u=node.text or ''
    q=urlsplit(u)
    if q.scheme!='https' or q.netloc!=host:continue
    path=q.path.strip('/')
    choices=[path+'.html',path+'/index.html'] if path else ['index.html']
    if any(f in changed and (root/f).is_file() for f in choices):urls.append(u)
if not urls:
    print('No changed canonical pages to notify.')
    sys.exit(0)
with urlopen(Request(location,headers={'User-Agent':'RajkotBlog-IndexNow/1.0'}),timeout=20) as resp:
    if resp.status!=200 or resp.url!=location or resp.read().decode().strip()!=key:
        raise SystemExit('Live IndexNow key verification failed.')
endpoint='https://api.indexnow.org/indexnow'
for i in range(0,len(urls),10000):
    chunk=urls[i:i+10000]
    data=json.dumps({'host':host,'key':key,'keyLocation':location,'urlList':chunk}).encode()
    req=Request(endpoint,data=data,headers={'Content-Type':'application/json; charset=utf-8','User-Agent':'RajkotBlog-IndexNow/1.0'},method='POST')
    try:
        with urlopen(req,timeout=30) as resp:
            if resp.status not in (200,202):raise SystemExit(f'Unexpected IndexNow HTTP {resp.status}.')
            print(f'IndexNow HTTP {resp.status}: submitted {len(chunk)} changed URLs; indexing is not guaranteed.')
    except HTTPError as exc:
        raise SystemExit(f'IndexNow submission failed: HTTP {exc.code}.') from exc
