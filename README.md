# Sintene marketing website

The site serves static, pre-rendered English and Turkish pages through Cloudflare Workers Static Assets. `public/` contains the committed deployment output, so the existing `wrangler.jsonc` assets directory and deployment workflow continue to work without an additional build step.

## Editing the site

- `site/pages/` contains the six English page templates, one per logical page.
- `site/layout.html` contains shared navigation, call to action, footer and brand symbols.
- `site/intro.html` contains the existing home-page opening animation.
- `site/translations-tr.json` contains Turkish translations for visible content and accessible labels. Missing translations fail the build.
- `site/build.py` defines both languages' public URLs, titles, descriptions and generates all HTML, canonical and hreflang links, structured data, legacy fragment redirects, robots.txt and sitemap.xml.
- `public/assets/styles.css` and `public/assets/main.js` contain shared styles and interactive behavior.

Requirements: Python 3.10+. No external Python package is needed for the static build and validation. Node.js is useful for JavaScript syntax checks.

```sh
python site/build.py
python site/check.py
node --check public/assets/main.js
node --check public/assets/legacy.js
```

After changing templates, translations or routes, regenerate and commit the generated HTML and other changed files in `public/` together with the source changes. `python site/build.py --check` verifies that generated files match their sources.

## Local preview

```sh
python site/preview.py
```

Open `http://127.0.0.1:8787/` or `http://127.0.0.1:8787/tr/`. The local preview handles extensionless HTML routes and directory indexes for convenience. For the actual Cloudflare runtime, use `npx wrangler dev` in an environment with Wrangler available. Use the preview environment before approving a production merge.

The existing English root remains the default. Turkish pages use `/tr/`, each has a reciprocal language switch and a self-referencing canonical. The legacy `#/` route formats are handled by `public/assets/legacy.js` on the language home pages; ordinary section anchors remain usable. Search Console and analytics account configuration are performed separately.
