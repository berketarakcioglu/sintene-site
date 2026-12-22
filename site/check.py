"""Validate the complete generated website without a browser or external packages."""
import json
from html.parser import HTMLParser
from urllib.parse import urlsplit
from xml.etree import ElementTree

from build import LANGUAGES, ORIGIN, PAGES, PUBLIC, absolute, build, output_path, url


class Page(HTMLParser):
    def __init__(self, markup):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.json_ld = []
        self.in_json_ld = False
        self.titles = []
        self.in_title = False
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == 'script' and attrs.get('type') == 'application/ld+json':
            self.in_json_ld = True
        if tag == 'title':
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_json_ld = False
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if self.in_json_ld:
            self.json_ld.append(json.loads(data))
        if self.in_title:
            self.titles.append(data)

    def elements(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


def check():
    build(check=True)
    titles, descriptions, urls = set(), set(), set()
    for page in PAGES:
        for language in LANGUAGES:
            route, expected_title, expected_description = PAGES[page][language]
            raw = output_path(route).read_text(encoding='utf-8')
            parsed = Page(raw)
            assert parsed.elements('html')[0]['lang'] == language, route
            assert len(parsed.elements('h1')) == 1, route
            sections = [attrs for attrs in parsed.elements('section') if attrs.get('data-page')]
            assert len(sections) == 1 and sections[0]['data-page'] == page and 'hidden' not in sections[0], route
            assert parsed.titles == [expected_title], route
            assert expected_title not in titles and expected_description not in descriptions, route
            titles.add(expected_title)
            descriptions.add(expected_description)
            links = parsed.elements('link')
            canonical = [a['href'] for a in links if a.get('rel') == 'canonical']
            assert canonical == [absolute(language, page)], route
            alternates = {a['hreflang']: a['href'] for a in links if a.get('rel') == 'alternate'}
            assert alternates == {'en': absolute('en', page), 'tr': absolute('tr', page),
                                  'x-default': absolute('en', page)}, route
            metas = {a.get('name') or a.get('property'): a.get('content') for a in parsed.elements('meta')}
            assert metas['description'] == expected_description and metas['og:url'] == canonical[0], route
            assert metas['og:title'] == expected_title and metas['og:description'] == expected_description, route
            assert len(parsed.json_ld) == 1, route
            graph = parsed.json_ld[0]['@graph']
            assert graph[-1]['url'] == canonical[0] and graph[-1]['inLanguage'] == language, route
            nav = parsed.elements('a')
            language_link = [a for a in nav if a.get('class') == 'language-switch']
            other = 'tr' if language == 'en' else 'en'
            assert len(language_link) == 1 and language_link[0]['href'] == url(other, page), route
            internal = [a['href'] for a in nav if a.get('href', '').startswith('/')]
            assert set(url(language, key) for key in PAGES) <= set(internal), route
            for href in internal:
                assert output_path(urlsplit(href).path).is_file(), (route, href)
            assert not any(a.get('href', '').startswith('#/') for a in nav), route
            assert '/assets/main.js' in [a.get('src') for a in parsed.elements('script')], route
            assert '/assets/styles.css' in [a.get('href') for a in links], route
            if page in ('pilot', 'contact'):
                assert any(a.get('href', '').startswith('mailto:info@sintene.ai?subject=') for a in nav), route
            urls.add(canonical[0])
    sitemap = ElementTree.parse(PUBLIC / 'sitemap.xml')
    locs = [node.text for node in sitemap.findall('.//{*}loc')]
    assert len(locs) == len(set(locs)) == len(urls) == 12
    assert set(locs) == urls
    assert 'Sitemap: ' + ORIGIN + '/sitemap.xml' in (PUBLIC / 'robots.txt').read_text(encoding='utf-8')
    print('Validated 12 pages, navigation, localized metadata, structured data, and sitemap.')


if __name__ == '__main__':
    check()
