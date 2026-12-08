/* Temporary Adsterra ads: direct display in selected regions, no extra consent prompt. */
(async () => {
  "use strict";
  const ENABLED=true, KEY="rajkot.adsterra.v1";
  if(!ENABLED || window.__rajkotAdsterra || !document.body)return;
  window.__rajkotAdsterra=true;
  const path=location.pathname.replace(/\/+$/,"")||"/", home=path==="/";
  const article=/^\/articles\/[a-z0-9-]+(?:\.html)?$/.test(path)&&document.querySelector('meta[property="og:type"][content="article"]');
  const archive=/^\/articles(?:\/(?:page\/\d+|category\/[a-z-]+(?:\/page\/\d+)?))?$/.test(path);
  if(!home&&!archive&&(!article||/(?:kids|children|child-|bal-bhavan|hospital|aiims|medical|health|patient|vaccin|blood-bank)/i.test(path)))return;
  if(navigator.globalPrivacyControl===true||navigator.doNotTrack==="1")return;
  let optedOut=false;
  try{optedOut=JSON.parse(localStorage.getItem(KEY))?.choice==="deny";}catch(_){return;}
  const main=document.querySelector("main");if(!main)return;
  // Same-origin country check only. Fail closed for unidentified or other regions.
  let country="";
  try{
    const response=await fetch("/cdn-cgi/trace",{cache:"no-store",credentials:"omit",signal:AbortSignal.timeout(3500)});
    if(response.ok)country=(await response.text()).match(/^loc=([A-Z]{2})\r?$/m)?.[1]||"";
  }catch(_){}
  if(!["IN","PK"].includes(country))return;
  const style=document.createElement("style");
  style.textContent=".rj-ad{box-sizing:border-box;width:100%;max-width:100%;margin:20px auto;text-align:center;overflow:hidden;clear:both}.rj-ad-label{display:block;font:11px/18px system-ui,sans-serif;color:#647487;letter-spacing:.045em;text-transform:uppercase;margin-bottom:4px}.rj-ad-body{margin:auto;max-width:100%;overflow:hidden}.rj-ad-body iframe{max-width:100%;border:0}.rj-ad-settings{display:block;margin:16px auto;color:#647487;background:transparent;border:0;text-decoration:underline;font:12px/1.5 system-ui,sans-serif;cursor:pointer}.rj-ad-settings:focus-visible{outline:3px solid #f36b35}";
  document.head.appendChild(style);
  const opt=document.createElement("button");
  opt.type="button";opt.className="rj-ad-settings";opt.textContent=optedOut?"Enable display ads":"Disable display ads";
  main.appendChild(opt);
  opt.addEventListener("click",()=>{try{localStorage.setItem(KEY,JSON.stringify({choice:optedOut?"allow":"deny",time:Date.now()}));location.reload();}catch(_){}});
  window.addEventListener("storage",e=>{if(e.key===KEY||e.key===null)location.reload();});
  if(optedOut)return;
  const units={
    mobile:{key:"ddb885f33fd78d29f4a41c57ba2e3f74",width:320,height:50},
    rectangle:{key:"74d0689ebd97336408e7e3161b9a9378",width:300,height:250},
    desktop:{key:"581b2d651d867f81ecdf40c36ff1bc2a",width:728,height:90},
    native:{key:"cb79acb8068e2d37ee06e860a096a3d6",width:728,height:200}
  };
  let queue=Promise.resolve();
  function insert(anchor,format,before=false,eager=false){
    if(!anchor)return;
    const u=units[format],native=format==="native",slot=document.createElement("aside"),label=document.createElement("span"),body=document.createElement("div");
    slot.className="rj-ad";slot.dataset.adFormat=format;slot.setAttribute("aria-label","Advertisement");
    if(home)slot.style.maxWidth="min(1180px, calc(100% - 40px))";
    label.className="rj-ad-label";label.textContent="Advertisement";
    body.className="rj-ad-body";body.style.width=native?"100%":u.width+"px";body.style.minHeight=u.height+"px";
    slot.append(label,body);if(before)anchor.before(slot);else anchor.after(slot);
    const width=slot.getBoundingClientRect().width;
    if(width<u.width){slot.remove();return;}
    let requested=false;
    const load=()=>{
      if(requested)return;requested=true;
      if(native){
        const holder=document.createElement("div");holder.id="container-"+u.key;body.appendChild(holder);
        const script=document.createElement("script");script.async=true;script.setAttribute("data-cfasync","false");script.src="https://bauval.org/21/"+u.key;script.onerror=()=>slot.remove();body.insertBefore(script,holder);
        return;
      }
      // Use the provided banner tag directly in the page; serialize global atOptions.
      queue=queue.then(()=>new Promise(resolve=>{
        window.atOptions={key:u.key,format:"iframe",height:u.height,width:u.width,params:{}};
        const script=document.createElement("script");script.async=false;script.setAttribute("data-cfasync","false");
        script.src="https://bauval.org/22/"+u.key;
        script.onload=()=>resolve();script.onerror=()=>{slot.remove();resolve();};
        body.appendChild(script);
      }));
    };
    if(eager||!("IntersectionObserver" in window)){load();return;}
    const observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){observer.disconnect();load();}},{rootMargin:"300px 0px"});observer.observe(slot);
  }
  const top=home?main.querySelector(".home-intro"):archive?(main.querySelector(".category-pills")||main.querySelector(".category-count")||main.firstElementChild):main.querySelector("h1");
  const available=home?Math.min(1180,document.documentElement.clientWidth-40):main.getBoundingClientRect().width-parseFloat(getComputedStyle(main).paddingLeft||"0")-parseFloat(getComputedStyle(main).paddingRight||"0");
  const desktopViewport=document.documentElement.clientWidth>=768;
  const topFormat=available>=728&&desktopViewport?"desktop":available>=320?"mobile":available>=300?"rectangle":null;
  if(topFormat)insert(top,topFormat,false,true);
  if(article){
    const h=[...main.querySelectorAll("h2")];
    if(h.length>=2&&available>=300&&topFormat!=="rectangle")insert(h[Math.floor(h.length/2)],"rectangle",true);
    if(h.length>=4&&available>=728)insert(opt,"native",true);
  }else if(archive){
    const grid=main.querySelector(".grid");
    if(grid&&available>=728)insert(grid,"native");
    else if(grid&&available>=300&&topFormat!=="rectangle")insert(grid,"rectangle");
  }else{
    const bottom=main.querySelector(".about-strip");
    if(available>=728)insert(bottom,"native",true);
    else if(available>=300)insert(bottom,"rectangle",true);
  }
})();
