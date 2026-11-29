# Rajkot.blog

Static, responsive starter for a Rajkot city portal and local news publication.

## Deploy free to Cloudflare Pages

1. Create a GitHub repository (e.g. `rajkot-blog`) and upload `index.html`, `robots.txt`, `sitemap.xml` to its root.
2. In Cloudflare Dashboard > Workers & Pages > Create > Pages > Connect to Git, select the repository.
3. Select **no framework**, leave build command empty, set output directory to `/` (repository root). If your Cloudflare UI requires a build command, use `exit 0`.
4. Deploy and check the generated `*.pages.dev` URL.
5. In Pages > Custom domains, add `rajkot.blog` and follow the displayed DNS instructions.
6. At Dynadot, update nameservers to the exact pair Cloudflare provides **only after** adding the domain to Cloudflare and checking existing DNS/email records. DNS propagation may take time.

## Editorial note
This is a launch-ready design **starter**, not a live news feed. Add dated, sourced, reviewed articles before claiming news coverage. The editorial email is a placeholder and must be configured before public use.

## Permanent homepage heading

Keep exactly one homepage H1 inside `<main>`: `<h1 id="homepage-heading">Rajkot News, Travel, Food, Business &amp; Education</h1>`. It belongs to the permanent `.home-intro` block, not the rotating `.feature` section. When updating the featured article, retain `<h2 id="hero-heading">` and its `aria-labelledby` relationship, and update only its title, description, label and link. Do not replace or regenerate the permanent H1. The live SEO audit independently checks the repository and deployed homepage against this contract on pushes and daily runs; it fails if the heading is missing, duplicated or changed.

## Analytics integration

Every published HTML page must include exactly once before `</head>`:

```html
<script id="rajkot-analytics" src="/assets/analytics-consent.js" defer></script>
```

Do not add a direct Google or GTM tag. This shared consent script enables GA4 G-R2H3RKBH7G only after affirmative consent; advertising consent is denied. The daily live audit checks all sitemap pages and the deployed script. Verify actual events in GA4 Realtime. Before AdSense, separately review applicable advertising CMP requirements.

## Homepage freshness

Prepend each new editorial batch to the first `#latest .story-grid`, newest or editorial lead first. Keep the static `.feature` and `.breaking` fallback synchronized when publishing. The shared `assets/homepage-freshness.js` also selects the first latest card and first news card on page load, using the existing local links and text only, so the visible hero and news strip follow new content without a separate manual rotation. It does not alter the permanent H1. With JavaScript disabled, the static fallback is displayed.

## AdSense ownership verification (pre-approval)

The homepage includes the AdSense account verification meta tag and `/ads.txt` declares the associated Google publisher account. These are non-executable verification methods. Do not load the advertising script or enable ad placements until the site is approved and advertising consent, privacy disclosures and a Google-certified CMP for applicable regions have been configured and checked. Keep the existing optional GA4 consent separate; analytics acceptance is not advertising consent.

## AdSense regional privacy messages (dashboard published)

European regulations and US state messages have been published by the account owner. The shared `assets/analytics-consent.js` script now loads the standard AdSense script once, independently of the optional GA4 opt-in, on pages using the existing sitewide tag. It initializes conservative consent-mode defaults before loading external Google tags, and local GA4 changes update analytics storage only. Google Signals and GA ad-personalization signals remain disabled. Keep the CMP's optional analytics consent-mode mapping disabled while using a separate local GA4 choice; do not let a GA click overwrite advertising choices. Auto ads must remain off and no ad units should be inserted until approval and live CMP tests are complete. Test in a fresh incognito window using `?fc=alwaysshow&fctype=gdpr` and `?fc=alwaysshow&fctype=ccpa`, including consent withdrawal, opt-out links, and mobile layout. A successful deploy is not proof of regulatory compliance or runtime behavior.
