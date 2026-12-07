#!/usr/bin/env python3
"""Offline, package-only checks. Run build.py --cloudflare first."""
from html.parser import HTMLParser
from html import escape
from pathlib import Path
import json
import re
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree
from tabiji import TABIJI_PATHS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist-cloudflare'
BASE = 'https://yutchiapps.com/'
CATALOG = json.loads((ROOT / 'data/products.json').read_text())
CONTACT = 'support@yutchiapps.com'
assert CATALOG['contact'] == CONTACT
PRODUCTS = CATALOG['products']
GUIDES = {'csv-preflight', 'file-transfer-preflight', 'release-preflight', 'signals'}
GUIDE_PATHS = {
    f'{lang}apps/{app}/{kind}/'
    for lang in ('', 'en/') for app in GUIDES for kind in ('support', 'privacy')
}
ASSETS = {
    'assets/yutchi-developer-avatar.png',
    *(p['icon'] for p in PRODUCTS),
    *(p['previous_icon'] for p in PRODUCTS if 'previous_icon' in p),
    *(shot['src'] for p in PRODUCTS for shot in p['screenshots']),
    *(shot['src'] for p in PRODUCTS for shots in p.get('localized_screenshots', {}).values() for shot in shots),
    *(p['upcoming_release']['icon'] for p in PRODUCTS if 'upcoming_release' in p),
    *(shot['src'] for p in PRODUCTS if 'upcoming_release' in p
      for shots in p['upcoming_release']['screenshots'].values() for shot in shots),
}

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.structured_data = []
        self.json_ld = False
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == 'script' and attrs.get('type') == 'application/ld+json':
            self.json_ld = True
    def handle_data(self, data):
        if self.json_ld:
            self.structured_data.append(data)
    def handle_endtag(self, tag):
        if tag == 'script':
            self.json_ld = False

def listed_url(path):
    return BASE + str(path.relative_to(OUT)).removesuffix('index.html')

def check_matanenote(page, raw, canonical, product, lang):
    title = product['seo_title'][lang]
    description = product['seo_description'][lang]
    assert f'<title>{escape(title)}</title>' in raw, canonical
    assert ('Hair Salons' if lang == 'en' else '美容室・個人サロン') in title, canonical
    for attr, name, value in (
        ('name', 'description', description),
        ('property', 'og:description', description),
        ('property', 'og:title', title),
    ):
        assert [a.get('content') for tag, a in page.tags if tag == 'meta' and a.get(attr) == name] == [value], canonical
    intro = re.search(r'<section class="container product-intro">(.+?)</section>', raw, re.S)
    cta = 'Make your first note' if lang == 'en' else '最初のメモの作り方'
    assert intro and f'href="#quick-start" class="button secondary">{cta}</a>' in intro[1], canonical
    example = product['salon_note_example'][lang]
    section = re.search(r'<section\b[^>]* id="quick-start" aria-labelledby="quick-start-heading">(.+?)</section>', raw, re.S)
    assert section and f'<h2 id="quick-start-heading">{escape(example["title"])}</h2>' in section[1], canonical
    assert escape(example['disclosure']) in section[1], canonical
    steps = re.findall(r'<li><strong>(.*?)</strong><p>(.*?)</p></li>', section[1])
    assert steps == [(escape(label), escape(detail)) for label, detail in example['steps']], canonical
    assert len(steps) == 3 and '<ol>' in section[1] and 'QR' not in section[1], canonical
    markers = ('Add Your First Note', 'Next time', 'Search the list') if lang == 'en' else ('最初のメモを追加', 'これからの話題', '一覧で')
    assert all(marker in step[1] for marker, step in zip(markers, steps)), canonical
    boundaries = ('does not record audio', 'manage appointments', 'Notes stay on the device') if lang == 'en' else ('会話は録音しません', '予約の受付や管理はできません', 'メモは端末内に保存')
    assert all(boundary in raw for boundary in boundaries), canonical
    assert all(f'<figcaption>{escape(shot["alt"])}</figcaption>' in raw
               for shot in product['localized_screenshots'][lang]), canonical

def check_product(page, raw, canonical, product, lang):
    assert len(page.structured_data) == 1, canonical
    schema = json.loads(page.structured_data[0])
    assert schema['@context'] == 'https://schema.org', canonical
    app, breadcrumbs = schema['@graph']
    for field, expected in (
        ('name', product['store_name']),
        ('url', canonical),
        ('description', product['summary'][lang]),
        ('applicationCategory', product['category']),
        ('softwareVersion', product['version']),
        ('operatingSystem', product['os'][lang]),
    ):
        assert app[field] == expected, (canonical, field)
    assert app['@type'] == 'SoftwareApplication', canonical
    assert 'aggregateRating' not in app and 'review' not in app, canonical
    region = 'us' if lang == 'en' and 'us' in product['store_urls'] else 'jp'
    price = product['prices'][region]
    assert app['downloadUrl'] == app['offers']['url'] == product['store_urls'][region], canonical
    assert (app['offers']['price'], app['offers']['priceCurrency']) == (price['price'], price['currency']), canonical
    assert escape(product['summary'][lang]) in raw, canonical
    catalog = BASE + ('en/' if lang == 'en' else '') + 'apps/'
    assert breadcrumbs['@type'] == 'BreadcrumbList', canonical
    assert [(item['position'], item['name'], item['item']) for item in breadcrumbs['itemListElement']] == [
        (1, 'All apps' if lang == 'en' else 'アプリ一覧', catalog),
        (2, product['name'][lang], canonical),
    ], canonical
    assert ('a', {'class': 'breadcrumb', 'href': urlsplit(catalog).path}) in page.tags, canonical
    if 'workflow' in product:
        workflow = product['workflow'][lang]
        assert f'<h2>{escape(workflow["title"])}</h2>' in raw, canonical
        assert all(f'<li>{escape(step)}</li>' in raw for step in workflow['steps']), canonical
    if product['id'] == 'matanenote':
        check_matanenote(page, raw, canonical, product, lang)

def check():
    urls = {el.text for el in ElementTree.parse(OUT / 'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
    pages = set(OUT.rglob('index.html'))
    policy = OUT / 'itsutsuki/privacy/index.html'
    assert policy in pages and '/portfolio-site/' not in policy.read_text()
    assert len(urls) == 38 and {BASE + route for route in GUIDE_PATHS} <= urls
    tabiji_pages = {OUT / route / 'index.html' for route in TABIJI_PATHS.values()}
    assert tabiji_pages <= pages
    assert urls == {listed_url(p) for p in pages - {policy} - tabiji_pages}
    expected_files = {str(p.relative_to(OUT)) for p in pages} | ASSETS | {
        'sitemap.xml', 'robots.txt', 'site.js', 'analytics.js', 'styles.css', 'tabiji.js', '_redirects',
    }
    assert expected_files == {str(p.relative_to(OUT)) for p in OUT.rglob('*') if p.is_file()}
    products_by_route = {
        ('matanenote/' if p['id'] == 'matanenote' else f"apps/{p['id']}/"): p for p in PRODUCTS
    }
    parsed_pages = {}
    for p in pages:
        raw = p.read_text()
        page = Page()
        page.feed(raw)
        parsed_pages[p] = (raw, page)
    for p, (raw, page) in parsed_pages.items():
        assert "yutchi.apps@gmail.com" not in raw.casefold(), p
        contacts = [a["href"] for _, a in page.tags if a.get("href", "").startswith("mailto:")]
        assert contacts and all(urlsplit(link).path == CONTACT for link in contacts), (p, contacts)
        assert 'google-site-verification' not in raw and '/portfolio-site/' not in raw and 'github.io' not in raw.lower() and 'chiba-yu94' not in raw.lower(), p
        canon = listed_url(p)
        if p != policy:
            assert sum(tag == 'h1' for tag, _ in page.tags) == 1, p
            assert [a.get('href') for tag, a in page.tags if tag == 'link' and a.get('rel') == 'canonical'] == [canon], p
            if p in tabiji_pages:
                alternates = {lang: BASE + path for lang, path in TABIJI_PATHS.items()}
                assert [a.get('content') for tag, a in page.tags if tag == 'meta' and a.get('name') == 'robots'] == ['noindex'], p
                assert not page.structured_data, p
            else:
                ja = canon.replace(BASE + 'en/', BASE, 1)
                alternates = {'ja': ja, 'en': BASE + 'en/' + ja.removeprefix(BASE)}
            alternates['x-default'] = alternates['ja']
            assert {a['hreflang']: a['href'] for tag, a in page.tags if tag == 'link' and 'hreflang' in a} == alternates, p
            guide = canon.removeprefix(BASE) in GUIDE_PATHS
            route = canon.removeprefix(BASE)
            if route in ('', 'en/'):
                hero = re.search(r'<p class="hero-subtitle">(.+?)</p>', raw, re.S)
                label = 'MataneNote' if route else 'またねノート'
                assert hero and f'href="/{route}matanenote/" class="hero-product-link">{label}</a>' in hero[1], p
            product = products_by_route.get(route.removeprefix('en/'))
            if product:
                check_product(page, raw, canon, product, 'en' if route.startswith('en/') else 'ja')
            assert any(tag == 'script' and a.get('src') == '/analytics.js' for tag, a in page.tags) == (not guide), p
            if guide:
                assert 'site-measurement-config' not in raw and 'data-analytics-settings' not in raw and 'googletagmanager' not in raw, p
        for tag, attrs in page.tags:
            for attr in ('href', 'src'):
                link = attrs.get(attr)
                if not link:
                    continue
                target = urlsplit(urljoin(canon, link))
                if target.netloc == urlsplit(BASE).netloc:
                    rel = target.path.lstrip('/')
                    destination = OUT / (rel + 'index.html' if target.path.endswith('/') else rel)
                    assert destination.is_file(), (p, link)
                    if target.fragment and destination in parsed_pages:
                        anchor = unquote(target.fragment)
                        assert sum(a.get('id') == anchor for _, a in parsed_pages[destination][1].tags) == 1, (p, link)
    for name in ('sitemap.xml', 'robots.txt', 'analytics.js', 'site.js'):
        assert 'chiba-yu94' not in (OUT / name).read_text(), name
    assert f'Sitemap: {BASE}sitemap.xml' in (OUT / 'robots.txt').read_text()
    redirects = [line.split() for line in (OUT / '_redirects').read_text().splitlines()]
    assert redirects[:3] == [['/portfolio-site', '/', '301'], ['/portfolio-site/', '/', '301'],
                            ['/portfolio-site/*', '/:splat', '301']]
    assert len({source for source, _, _ in redirects}) == len(redirects) == 43
    assert {target.lstrip('/') for source, target, status in redirects[3:] if status == '301'} == GUIDE_PATHS - {
        'en/apps/signals/support/', 'en/apps/signals/privacy/'}
    print('PASS: 38 sitemap pages, 3 noindex Tabiji pages, two localized MataneNote quick starts and home entries, product structured data and workflows, 16 untracked guide/policy pages, local links and anchors, scoped redirects, runtime-only package.')


if __name__ == '__main__':
    check()
