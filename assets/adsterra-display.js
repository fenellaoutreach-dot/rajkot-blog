/* Rajkot.blog: temporary Adsterra display ads. Disable this switch to remove all placements. */
(() => {
  "use strict";
  const ENABLED = true, KEY = "rajkot.adsterra.v1", MAX = 180*86400000;
  if (!ENABLED || window.__rajkotAdsterra || !document.body) return;
  window.__rajkotAdsterra = true;
  const path = location.pathname.replace(/\/+$/, "") || "/";
  const home = path === "/";
  const article = /^\/articles\/[a-z0-9-]+(?:\.html)?$/.test(path) && document.querySelector('meta[property="og:type"][content="article"]');
  // Do not monetize legal pages, archives, sensitive medical guides or child-focused content.
  if (!home && (!article || /(?:kids|children|child-|bal-bhavan|hospital|aiims|medical|health|patient|vaccin|blood-bank)/i.test(path))) return;
  const main = document.querySelector("main");
  if (!main) return;
  const gpc = navigator.globalPrivacyControl === true;
  let choice = null;
  try {
    const saved = JSON.parse(localStorage.getItem(KEY));
    if (saved && ["allow","deny"].includes(saved.choice) && Date.now()-saved.time >= 0 && Date.now()-saved.time < MAX) choice = saved.choice;
  } catch (_) {}
  if (gpc) choice = "deny";
  const css = document.createElement("style");
  css.textContent = ".rj-ad{box-sizing:border-box;width:100%;max-width:100%;margin:24px auto;text-align:center;overflow:hidden;clear:both}.rj-ad-label{display:block;font:11px/18px system-ui,sans-serif;color:#647487;letter-spacing:.045em;text-transform:uppercase;margin:0 0 4px}.rj-ad iframe{display:block;border:0;margin:0 auto;max-width:100%;background:transparent}.rj-ad-choice{box-sizing:border-box;max-width:760px;margin:18px auto;padding:14px;border:1px solid #dce4ea;border-radius:8px;background:#fff;color:#172e3e;font:14px/1.5 system-ui,sans-serif;text-align:left}.rj-ad-choice p{margin:0 0 10px;font:inherit}.rj-ad-choice button,.rj-ad-settings{font:600 13px/1.4 system-ui,sans-serif;border:1px solid #627383;border-radius:5px;padding:7px 12px;background:#fff;color:#172e3e;cursor:pointer;margin:3px 8px 3px 0}.rj-ad-settings{display:block;margin:14px auto}.rj-ad-choice a{color:#125078;text-decoration:underline}.rj-ad-choice button:focus-visible,.rj-ad-settings:focus-visible{outline:3px solid #f36b35;outline-offset:2px}.rj-ad-choice[hidden]{display:none!important}";
  document.head.appendChild(css);
  const topAnchor = home ? main.querySelector(".home-intro") : (main.querySelector("h1") || main.querySelector("figure"));
  if (!topAnchor) return;
  const prefs = document.createElement("section");
  prefs.className = "rj-ad-choice";
  prefs.setAttribute("aria-label","Advertising privacy choices");
  prefs.innerHTML = '<p><strong>Advertising preferences</strong><br>Optional third-party ads help fund Rajkot.blog. Adsterra and its partners may use cookies or similar identifiers to serve and measure ads. You can accept or reject these ads separately from analytics. <a href="/privacy-policy/">Privacy policy</a>.</p><button type="button" data-ad-choice="allow">Accept ads</button><button type="button" data-ad-choice="deny">Reject ads</button>';
  prefs.hidden = choice !== null;
  topAnchor.after(prefs);
  if(home) prefs.style.width="min(760px, calc(100% - 40px))";
  const settings = document.createElement("button");
  settings.type = "button"; settings.className = "rj-ad-settings"; settings.textContent = "Advertising choices";
  topAnchor.after(settings);
  if(choice===null) settings.hidden=true;
  settings.addEventListener("click",() => {prefs.hidden=false; prefs.scrollIntoView({block:"center"}); prefs.querySelector("button").focus();});
  if (gpc) {prefs.querySelector('[data-ad-choice="allow"]').disabled=true; prefs.querySelector("p").append(" Your browser's Global Privacy Control signal is enabled.");}
  prefs.addEventListener("click",e => {
    const value=e.target.dataset.adChoice;
    if (!["allow","deny"].includes(value) || (value==="allow" && gpc)) return;
    try {localStorage.setItem(KEY,JSON.stringify({choice:value,time:Date.now()}));}
    catch (_) {prefs.querySelector("p").append(" Your browser could not save this choice; ads remain off.");return;}
    location.reload();
  });
  window.addEventListener("storage",e => {if(e.key===KEY || e.key===null) location.reload();});
  if (choice !== "allow") return;
  settings.style.margin="4px auto";
  const banners = {
    mobile:{key:"ddb885f33fd78d29f4a41c57ba2e3f74",width:320,height:50},
    rectangle:{key:"74d0689ebd97336408e7e3161b9a9378",width:300,height:250},
    desktop:{key:"581b2d651d867f81ecdf40c36ff1bc2a",width:728,height:90}
  };
  const nativeKey = "cb79acb8068e2d37ee06e860a096a3d6";
  function embed(anchor,format,before=false){
    if(!anchor) return;
    const unit=banners[format], isNative=format==="native";
    const slot=document.createElement("aside"); slot.className="rj-ad"; slot.dataset.adFormat=format;
    slot.setAttribute("aria-label","Advertisement");
    if(home) slot.style.maxWidth="min(1180px, calc(100% - 40px))";
    const label=document.createElement("span");label.className="rj-ad-label";label.textContent="Advertisement";
    const frame=document.createElement("iframe");
    frame.title="Advertisement";frame.loading="lazy";frame.referrerPolicy="strict-origin-when-cross-origin";
    // Each snippet gets an independent document and atOptions; prevent top-level navigation.
    frame.setAttribute("sandbox","allow-scripts allow-popups allow-popups-to-escape-sandbox");
    frame.width=isNative?"100%":String(unit.width);frame.height=isNative?"260":String(unit.height);
    frame.style.width=isNative?"100%":unit.width+"px";
    frame.style.height=(isNative?260:unit.height)+"px";
    const snippet=isNative
      ? '<script async fetchpriority="high" data-cfasync="false" src="https://bauval.org/21/'+nativeKey+'"><\/script><div id="container-'+nativeKey+'"></div>'
      : '<script>atOptions='+JSON.stringify({key:unit.key,format:"iframe",height:unit.height,width:unit.width,params:{}})+';<\/script><script data-cfasync="false" src="https://bauval.org/22/'+unit.key+'"><\/script>';
    const html='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>html,body{margin:0;padding:0;overflow:hidden;font:14px/1.4 system-ui,sans-serif;color:#172e3e}iframe{border:0;max-width:100%}</style></head><body>'+snippet+'</body></html>';
    slot.append(label,frame);
    if(before)anchor.before(slot);else anchor.after(slot);
    const width=slot.getBoundingClientRect().width;
    if(width < (isNative?728:unit.width)){slot.remove();return;}
    // Defer network requests until the ad is approaching the viewport; no refresh loops.
    const load=()=>{if(!frame.hasAttribute("srcdoc"))frame.srcdoc=html;};
    if(anchor===topAnchor){frame.loading="eager";load();}
    else if("IntersectionObserver" in window){
      const observer=new IntersectionObserver(entries=>{if(entries.some(entry=>entry.isIntersecting)){observer.disconnect();load();}},{rootMargin:"300px 0px"});
      observer.observe(slot);
    }else{load();}
  }
  const available=home?Math.min(1180,document.documentElement.clientWidth-40):main.getBoundingClientRect().width-parseFloat(getComputedStyle(main).paddingLeft||"0")-parseFloat(getComputedStyle(main).paddingRight||"0");
  if(available>=728 && document.documentElement.clientWidth>=768)embed(topAnchor,"desktop");
  else if(available>=320)embed(topAnchor,"mobile");
  if(article){
    const headings=[...main.querySelectorAll("h2")];
    if(headings.length>=4 && available>=300)embed(headings[Math.floor(headings.length/2)],"rectangle",true);
    if(available>=728 && headings.length>=4)embed(main.lastElementChild,"native",true);
  }else{
    const bottom=main.querySelector(".about-strip");
    if(available>=728 && bottom)embed(bottom,"native",true);
    else if(bottom && available>=300)embed(bottom,"rectangle",true);
  }
})();
