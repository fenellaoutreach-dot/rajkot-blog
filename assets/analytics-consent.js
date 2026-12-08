/* Optional GA4, basic consent mode. */
(() => {
  "use strict";
  const ID = "G-R2H3RKBH7G", KEY = "rajkot.analytics.v1", MAX = 180*86400000;
  if (window.__rajkotAnalytics) return;
  window.__rajkotAnalytics = true;
  const flag = "ga-disable-" + ID;
  window[flag] = true;
  // Keep advertising consent and the optional local GA4 choice distinct.
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function(){window.dataLayer.push(arguments);};
  window.gtag("consent","default",{analytics_storage:"denied",ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"});
  // AdSense supplies the published regional CMP. It is not gated by GA4 acceptance.
  // Auto ads remain disabled in the publisher dashboard; no ad units are requested here.
  if (!document.querySelector('script[src*="pagead2.googlesyndication.com/pagead/js/adsbygoogle.js"]')) {
    const ad = document.createElement("script");
    ad.id = "rajkot-adsense";
    ad.async = true;
    ad.crossOrigin = "anonymous";
    ad.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-8840732022208684";
    document.head.appendChild(ad);
  }
  let choice = null, loaded = false;
  try { const s = JSON.parse(localStorage.getItem(KEY)); if(s && ["allow","deny"].includes(s.choice) && Date.now()-s.time>=0 && Date.now()-s.time<MAX) choice=s.choice; } catch(e){}
  function save(v){ choice=v; try{localStorage.setItem(KEY,JSON.stringify({choice:v,time:Date.now()}));}catch(e){} }
  function clearCookies(){ document.cookie.split(";").forEach(item=>{ const n=item.split("=")[0].trim(); if(/^_ga(?:_|$)/.test(n)) ["","; Domain=rajkot.blog","; Domain=.rajkot.blog"].forEach(d=>{document.cookie=n+"=; Max-Age=0; Path=/; SameSite=Lax; Secure"+d;}); }); }
  function start(){
    if(loaded || choice!=="allow") return;
    loaded=true; window[flag]=false;
    window.dataLayer=window.dataLayer||[];
    window.gtag=window.gtag||function(){window.dataLayer.push(arguments);};
    // Local analytics acceptance never grants or resets advertising consent.
    window.gtag("consent","update",{analytics_storage:"granted"});
    window.gtag("js",new Date());
    let ref=""; try{if(document.referrer)ref=new URL(document.referrer).origin+"/";}catch(e){}
    window.gtag("config",ID,{allow_google_signals:false,allow_ad_personalization_signals:false,page_location:location.origin+location.pathname,page_referrer:ref});
    const s=document.createElement("script"); s.async=true; s.src="https://www.googletagmanager.com/gtag/js?id="+ID; document.head.appendChild(s);
  }
  const css=document.createElement("style");
  css.textContent="#rj-consent,#rj-privacy{box-sizing:border-box;z-index:90;font:14px/1.5 system-ui,sans-serif}#rj-consent{position:fixed;right:16px;bottom:16px;width:min(410px,calc(100vw - 32px));background:#fff;color:#172e3e;border:1px solid #cfdce4;border-radius:13px;padding:18px;box-shadow:0 8px 36px #10283e30}#rj-consent[hidden],#rj-privacy[hidden],#rj-consent button[hidden]{display:none!important}#rj-consent p{margin:8px 0 12px;color:#42566a;font-size:14px}#rj-consent strong{font-size:16px}#rj-consent a{color:#125078;text-decoration:underline}#rj-consent div{display:flex;gap:8px;flex-wrap:wrap}#rj-consent button,#rj-privacy{cursor:pointer;background:#10283e;color:#fff;border:1px solid #10283e;border-radius:8px;padding:9px 12px;font-weight:700;font-size:13px}#rj-privacy{position:fixed;right:12px;bottom:12px;padding:7px 10px;font-size:12px}#rj-consent button:focus-visible,#rj-privacy:focus-visible{outline:3px solid #f36b35;outline-offset:3px}";
  document.head.appendChild(css);
  const panel=document.createElement("section"); panel.id="rj-consent"; panel.setAttribute("aria-label","Analytics privacy choices");
  panel.innerHTML='<strong>Analytics preferences</strong><p>Optional Google Analytics helps us understand which Rajkot guides are useful. Accept or reject analytics cookies. Advertising privacy choices are separate. <a href="/privacy-policy/">Privacy policy</a>.</p><div><button type="button" data-choice="allow">Accept analytics</button><button type="button" data-choice="deny">Reject analytics</button><button type="button" data-choice="close" hidden>Close</button></div>';
  const toggle=document.createElement("button");toggle.id="rj-privacy";toggle.type="button";toggle.textContent="Analytics choices";toggle.setAttribute("aria-controls",panel.id);
  function close(){panel.hidden=true;toggle.hidden=false;toggle.setAttribute("aria-expanded","false");}
  function open(){panel.hidden=false;toggle.hidden=true;toggle.setAttribute("aria-expanded","true");panel.querySelector('[data-choice="close"]').hidden=choice===null;}
  panel.addEventListener("click",e=>{const v=e.target.dataset.choice;if(v==="allow"){save("allow");start();close();toggle.focus();}else if(v==="deny"){save("deny");window[flag]=true;window.gtag("consent","update",{analytics_storage:"denied"});clearCookies();if(loaded){location.reload();return;}close();toggle.focus();}else if(v==="close"&&choice!==null){close();toggle.focus();}});
  toggle.addEventListener("click",()=>{open();panel.querySelector('[data-choice="allow"]').focus();});
  document.body.append(panel,toggle);
  if(choice===null){clearCookies();open();}else{close();if(choice==="allow")start();else clearCookies();}
  window.addEventListener("storage",e=>{if(e.key===KEY||e.key===null)location.reload();});
})();

/* Temporary display advertising: independent from GA4 and Google CMP. */
(()=>{if(document.getElementById("rajkot-adsterra-loader"))return;const s=document.createElement("script");s.id="rajkot-adsterra-loader";s.src="/assets/adsterra-display.js?v=2";s.async=true;document.head.appendChild(s);})();
