"""Build the bilingual static site and sitemap (Python 3.10+, standard library only)."""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
PUBLIC = ROOT / 'public'
ORIGIN = 'https://sintene.ai'
EMAIL = 'info@sintene.ai'
LANGUAGES = ('en', 'tr')

# Keep URL, title and description together so metadata and language links cannot drift.
PAGES = {
    'home': {
        'en': ('/', 'AI Agent Testing for Chat and Voice | Sintene', 'Test customer-facing AI agents with realistic follow-up conversations and live calls. Find behavioural failures with quoted evidence before release.'),
        'tr': ('/tr/', 'Yapay Zekâ Ajanı Testleri | Sintene', 'Müşteri hizmetleri chatbotlarını ve sesli yapay zekâ ajanlarını gerçekçi konuşmalarla test edin. Yayın öncesinde davranış hatalarını kanıtlarıyla görün.'),
    },
    'solutions': {
        'en': ('/solutions', 'Conversational AI Testing by Industry | Sintene', 'Test chatbots and voice agents against sector-specific behavioural checklists for banking, insurance, telecom, healthcare and e-commerce.'),
        'tr': ('/tr/cozumler', 'Sektörel Chatbot ve Yapay Zekâ Ajanı Testleri | Sintene', 'Bankacılık, sigortacılık, telekomünikasyon, sağlık ve e-ticaret sektörlerine özel kontrol listeleriyle chatbot ve sesli ajanları test edin.'),
    },
    'how': {
        'en': ('/how-it-works', 'How AI Agent Evaluation Works | Sintene', 'Learn how realistic multi-turn customer simulations, voice calls and evidence-based evaluation reveal AI agent failures and support repeat testing.'),
        'tr': ('/tr/nasil-calisir', 'Yapay Zekâ Ajanı Testi Nasıl Çalışır? | Sintene', 'Gerçekçi çok turlu konuşmalar, canlı aramalar ve kanıta dayalı değerlendirme ile yapay zekâ ajanlarının davranış hatalarının nasıl tespit edildiğini öğrenin.'),
    },
    'pilot': {
        'en': ('/pilot', 'Start an AI Agent Testing Pilot | Sintene', 'Plan a focused pilot for your customer-facing chat or voice agent, with sector-specific scenarios and an evidence-based report.'),
        'tr': ('/tr/pilot', 'Yapay Zekâ Ajanı Pilot Test Çalışması | Sintene', 'Müşterilerle iletişim kuran yazılı veya sesli ajanınız için sektöre özel senaryolar ve kanıta dayalı rapor içeren bir pilot çalışma planlayın.'),
    },
    'about': {
        'en': ('/about', 'About Sintene | Evidence-Based AI Agent Testing', 'Meet Sintene, a testing platform focused on the gap between customer intent and AI agent behaviour, using realistic pressure and quoted evidence.'),
        'tr': ('/tr/hakkimizda', 'Sintene Hakkında | Kanıta Dayalı Yapay Zekâ Testleri', 'Sintene, müşterinin niyeti ile yapay zekâ ajanının davranışı arasındaki farkı gerçekçi konuşmalar ve doğrudan alıntılanan kanıtlarla test eder.'),
    },
    'contact': {
        'en': ('/contact', 'Contact Sintene | AI Agent Testing', 'Contact Sintene about testing your chatbot or voice AI agent and planning a sector-specific pilot.'),
        'tr': ('/tr/iletisim', 'İletişim | Sintene Yapay Zekâ Ajanı Testleri', 'Chatbot veya sesli yapay zekâ ajanınızın test edilmesi ve sektörünüze özel pilot çalışma için Sintene ile iletişime geçin.'),
    },
}

PILOT_EMAIL = {
    'en': ('Sintene pilot', 'Sector and agent:\nChat, voice or both:\nHow to reach it:\nLanguages:\nWhat changes most often:\nNext release date:\n'),
    'tr': ('Sintene pilot çalışma', 'Sektör ve ajan:\nYazılı sohbet, ses veya her ikisi:\nAjanınıza nasıl ulaşılır:\nDiller:\nEn sık değişen bileşenler:\nSonraki yayın tarihi:\n'),
}
TRANSLATIONS = json.loads((SITE / 'translations-tr.json').read_text(encoding='utf-8'))
LAYOUT = (SITE / 'layout.html').read_text(encoding='utf-8')
INTRO = (SITE / 'intro.html').read_text(encoding='utf-8')


def translate(markup: str) -> str:
    """Translate the visible text and accessible labels while keeping shared HTML markup."""
    def text_node(match: re.Match[str]) -> str:
        raw = match[0]
        value = raw.strip()
        if not value or value.isdigit() or value == '{{language_switch}}':
            return raw
        if value not in TRANSLATIONS:
            raise ValueError(f'Missing Turkish translation: {value!r}')
        return raw.replace(value, html.escape(TRANSLATIONS[value], quote=False), 1)

    def attr(match: re.Match[str]) -> str:
        name, value = match.groups()
        if value not in TRANSLATIONS:
            raise ValueError(f'Missing Turkish attribute translation: {value!r}')
        return f'{name}="{html.escape(TRANSLATIONS[value], quote=True)}"'

    markup = re.sub(r'(?<=>)[^<>]+(?=<)', text_node, markup)
    return re.sub(r'(aria-label|placeholder)="([^"]+)"', attr, markup)


def intro_markup(language: str) -> str:
    # The introductory animation is progressively enhanced. Its checkbox starts checked so
    # the content remains visible when JavaScript is unavailable.
    intro = INTRO.replace('id="bk" class="vh"', 'id="bk" class="vh" checked', 1)
    if language == 'en':
        return intro
    intro = intro.replace('aria-label="Skip intro"', 'aria-label="Açılışı geç"')
    intro = intro.replace('>Skip ›<', '>Geç ›<').replace('>Today<', '>Bugün<').replace('>Turn 1<', '>1. tur<')
    intro = intro.replace('>Testing for customer-facing AI agents<', '>Müşteriyle iletişim kuran yapay zekâ ajanları için testler<')
    lines = iter((
        ('Yapay zekâ ajanları artık müşterilerinizle konuşuyor.', .20, ()),
        ('İlk soruyu başarıyla yanıtlıyorlar.', 1.75, ('başarıyla',)),
        ('Sonra müşteriler itiraz ediyor.', 3.05, ('itiraz', 'ediyor.')),
        ('Sintene bundan sonra ne olduğunu test eder.', 4.45, ('Sintene', 'test')),
    ))

    def slide(match: re.Match[str]) -> str:
        sentence, offset, emphasis = next(lines)
        words = []
        for index, word in enumerate(sentence.split()):
            span = f'<span class="wd" style="animation-delay:{offset + .11 * index:.2f}s">{html.escape(word)}</span>'
            words.append(f'<em>{span}</em>' if word in emphasis else span)
        return '<p class="big7">' + ' '.join(words) + '</p>'

    return re.sub(r'<p class="big7">.*?</p>', slide, intro, flags=re.S)


def url(language: str, page: str) -> str:
    return PAGES[page][language][0]


def absolute(language: str, page: str) -> str:
    return ORIGIN + url(language, page)


def pilot_mail(language: str) -> str:
    subject, body = PILOT_EMAIL[language]
    return f'mailto:{EMAIL}?' + urlencode({'subject': subject, 'body': body}).replace('+', '%20')


def language_switch(language: str, page: str) -> str:
    target = 'tr' if language == 'en' else 'en'
    label = 'Türkçe' if target == 'tr' else 'English'
    accessible = 'Türkçeye geç' if target == 'tr' else 'Switch to English'
    return (f'<a class="language-switch" href="{url(target, page)}" lang="{target}" '
            f'hreflang="{target}" aria-label="{accessible}">{label}</a>')


def nav_links(markup: str, language: str, current: str) -> str:
    def link(match: re.Match[str]) -> str:
        target = match[1]
        active = ' aria-current="page"' if target == current else ''
        return f'href="{url(language, target)}"{active}'

    return re.sub(r'data-go="([^"]+)" href="[^"]+"', link, markup)


def structured_data(language: str, page: str, title: str, description: str) -> str:
    organization = {'@type': 'Organization', '@id': ORIGIN + '/#organization', 'name': 'Sintene',
                    'url': ORIGIN + '/', 'logo': ORIGIN + '/icon-512.png', 'email': EMAIL}
    website = {'@type': 'WebSite', '@id': ORIGIN + '/#website', 'name': 'Sintene', 'url': ORIGIN + '/',
               'publisher': {'@id': organization['@id']}, 'inLanguage': list(LANGUAGES)}
    webpage = {'@type': {'about': 'AboutPage', 'contact': 'ContactPage'}.get(page, 'WebPage'),
               '@id': absolute(language, page) + '#webpage', 'url': absolute(language, page),
               'name': title, 'description': description, 'inLanguage': language,
               'isPartOf': {'@id': website['@id']}, 'about': {'@id': organization['@id']}}
    return json.dumps({'@context': 'https://schema.org', '@graph': [organization, website, webpage]},
                      ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


def render(language: str, page: str) -> str:
    path, title, description = PAGES[page][language]
    content = (SITE / 'pages' / f'{page}.html').read_text(encoding='utf-8').strip()
    markup = LAYOUT.replace('{{page}}', content)
    if language == 'tr':
        markup = translate(markup)
    markup = markup.replace('{{language_switch}}', language_switch(language, page))
    markup = nav_links(markup, language, page)
    markup = markup.replace('data-mail="pilot" href="mailto:info@sintene.ai"',
                            f'href="{html.escape(pilot_mail(language), quote=True)}"')
    canonical = ORIGIN + path
    tag = 'en_US' if language == 'en' else 'tr_TR'
    alternate_tag = 'tr_TR' if language == 'en' else 'en_US'
    intro = intro_markup(language) if page == 'home' else ''
    # Hash migration code runs before the home page renders its opening animation.
    legacy = '<script src="/assets/legacy.js"></script>\n' if page == 'home' else ''
    return f'''<!doctype html>
<html lang="{language}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description, quote=True)}">
<meta name="theme-color" content="#0D1019">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="en" href="{absolute('en', page)}">
<link rel="alternate" hreflang="tr" href="{absolute('tr', page)}">
<link rel="alternate" hreflang="x-default" href="{absolute('en', page)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Sintene">
<meta property="og:title" content="{html.escape(title, quote=True)}">
<meta property="og:description" content="{html.escape(description, quote=True)}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="{tag}">
<meta property="og:locale:alternate" content="{alternate_tag}">
<meta property="og:image" content="{ORIGIN}/og-image_1200x630.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,400..800&display=swap">
<link rel="stylesheet" href="/assets/styles.css">
<noscript><style>.tabs .panel[hidden],#d2[hidden],#d3[hidden]{{display:block!important}}.tablist,.demo-act,.menu-btn{{display:none!important}}@media(max-width:1149px){{.hdr-in{{height:auto;flex-wrap:wrap;padding-block:10px}}.nav{{display:flex;order:3;flex-wrap:wrap;margin:0;width:100%}}}}</style></noscript>
<script type="application/ld+json">{structured_data(language, page, title, description)}</script>
{legacy}<script src="/assets/main.js" defer></script>
</head>
<body data-page="{page}">
{intro}
{markup}
</body>
</html>
'''


def output_path(path: str) -> Path:
    return PUBLIC / (path.lstrip('/') + 'index.html' if path.endswith('/') else path.lstrip('/') + '.html')


def sitemap() -> str:
    ET.register_namespace('', 'http://www.sitemaps.org/schemas/sitemap/0.9')
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    root = ET.Element(ns + 'urlset')
    for page in PAGES:
        for language in LANGUAGES:
            entry = ET.SubElement(root, ns + 'url')
            ET.SubElement(entry, ns + 'loc').text = absolute(language, page)
    ET.indent(root, space='  ')
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode') + '\n'


def legacy_js() -> str:
    # Map historical #/ links, including the older /en and /tr forms, to real URLs.
    aliases = {'': 'home', 'solutions': 'solutions', 'how-it-works': 'how', 'pilot': 'pilot',
               'about': 'about', 'contact': 'contact', 'cozumler': 'solutions',
               'nasil-calisir': 'how', 'hakkimizda': 'about', 'iletisim': 'contact'}
    routes = {language: {slug: url(language, page) for slug, page in aliases.items()} for language in LANGUAGES}
    return f'''// Generated by site/build.py. Old fragment links must be resolved in the browser.
(() => {{
  const routes = {json.dumps(routes, ensure_ascii=False, separators=(',', ':'))};
  function migrate() {{
    if (!location.hash.startsWith("#/")) return;
    const parts = location.hash.slice(2).split("/").filter(Boolean);
    let language = document.documentElement.lang;
    if (parts[0] === "en" || parts[0] === "tr") language = parts.shift();
    if (parts.length > 1) return;
    const slug = parts[0] || "";
    if (!Object.hasOwn(routes[language], slug)) return;
    const target = routes[language][slug];
    if (target === location.pathname) {{
      history.replaceState(null, "", target + location.search);
    }} else {{
      location.replace(target + location.search);
    }}
  }}
  migrate();
  window.addEventListener("hashchange", migrate);
}})();
'''


def build(check: bool) -> None:
    outputs = {output_path(url(language, page)): render(language, page)
               for page in PAGES for language in LANGUAGES}
    outputs[PUBLIC / 'sitemap.xml'] = sitemap()
    outputs[PUBLIC / 'robots.txt'] = 'User-agent: *\nAllow: /\n\nSitemap: ' + ORIGIN + '/sitemap.xml\n'
    outputs[PUBLIC / 'assets' / 'legacy.js'] = legacy_js()
    for path, content in outputs.items():
        if check:
            if not path.is_file() or path.read_text(encoding='utf-8') != content:
                raise SystemExit(f'Generated file is missing or out of date: {path.relative_to(ROOT)}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding='utf-8', newline='\n')
    print(f'{"Checked" if check else "Built"} {len(outputs)} static files.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if committed generated files differ from source.')
    build(parser.parse_args().check)
