"""Check crawler-visible routes, language links, identities and image budgets."""
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from html_tree import parse
from seo_data import SITE, GAME_ID, PERSON_ID


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def nodes(path):
    return list(parse(path.read_text(encoding='utf-8')).walk())


entries = ET.parse(ROOT / 'sitemap.xml').getroot()
ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
urls = [entry.find(ns + 'loc').text for entry in entries]
check(len(urls) == len(set(urls)), 'Duplicate sitemap URLs')
check(all(SITE + route in urls for route in ('/', '/uk/', '/press-kit.html')), 'Missing public SEO routes')
check(SITE + '/terms.html' not in urls, 'Legacy terms alias belongs outside the sitemap')
for url in urls:
    relative = url.removeprefix(SITE + '/')
    path = ROOT / (relative + 'index.html' if not relative or relative.endswith('/') else relative)
    page = nodes(path)
    check(path.is_file(), f'Missing sitemap destination: {url}')
    check(not any(n.tag == 'meta' and n.attrs.get('name') == 'robots' and 'noindex' in n.attrs.get('content', '') for n in page), f'Noindex in sitemap: {url}')
    check([n.attrs['href'] for n in page if n.tag == 'link' and n.attrs.get('rel') == 'canonical'] == [url], f'Canonical differs: {url}')
    for alt in (n for n in page if n.tag == 'link' and n.attrs.get('hreflang') in ('en', 'uk')):
        target = alt.attrs['href']
        check(target in urls, f'Alternate outside sitemap: {target}')

for language, name in (('en', 'index.html'), ('uk', 'uk/index.html')):
    path = ROOT / name
    page = nodes(path)
    check(next(n for n in page if n.tag == 'body').attrs.get('data-static-locale') == language, f'Locale is dynamic: {name}')
    check(any(n.has_class('header-nav') for n in page) and any(n.has_class('footer') for n in page), f'Navigation missing from HTML: {name}')
    check(not re.search(r'fetch\(["\'](?:header|footer)\.html', path.read_text(encoding='utf-8')), f'Runtime navigation fetch: {name}')
    check(any(n.attrs.get('id') == 'switch-to-ua' and n.attrs.get('href') == '/uk/' for n in page), 'Ukrainian switch is not a native route')
    faq = next(n for n in page if n.attrs.get('data-i18n') == 'home_faq_a4').text()
    check(('реклама' in faq if language == 'uk' else 'rewarded ads' in faq), f'Missing static FAQ translation: {name}')
    check(any(n.tag == 'link' and n.attrs.get('hreflang') == language and n.attrs.get('href') == SITE + ('/uk/' if language == 'uk' else '/') for n in page), f'Missing self hreflang: {name}')
    check(any(n.tag == 'noscript' for n in page), 'No-JS content must remain visible')
    for n in page:
        for attr in ('src', 'href', 'poster', 'data-src', 'data-halloween-src', 'data-halloween-poster'):
            value = n.attrs.get(attr, '')
            url = urlsplit(value)
            if not value or url.scheme or url.netloc or not url.path:
                continue
            target = ROOT / unquote(url.path).lstrip('/') if url.path.startswith('/') else path.parent / unquote(url.path)
            check(target.is_file() or (target / 'index.html').is_file(), f'Broken asset or link: {name} {value}')

for path in [ROOT / 'index.html', ROOT / 'uk/index.html', ROOT / 'press-kit.html', ROOT / 'partners/index.html', ROOT / 'about.html', ROOT / 'news_8.html']:
    graph = [obj for n in nodes(path) if n.tag == 'script' and n.attrs.get('type') == 'application/ld+json'
             for obj in json.loads(n.text()).get('@graph', [])]
    for obj in graph:
        if obj.get('@type') == 'Person':
            check(obj.get('@id') == PERSON_ID and obj.get('name') == 'Bogdan Kagitin', f'Split author identity: {path}')
        if obj.get('@id') == GAME_ID:
            check(obj.get('url') == SITE + '/' and obj.get('installUrl'), 'Game needs official URL and install destination')
            check(obj.get('offers', {}).get('price') == 0, 'Free installation must have the correct offer')
            check('aggregateRating' not in obj, 'Do not copy third-party ratings')

manifest = json.loads((ROOT / 'images/homePage_images/screenshots.json').read_text(encoding='utf-8'))
total = 0
for entry in manifest:
    for variant in entry['variants']:
        check((ROOT / variant['src']).stat().st_size == variant['bytes'], 'Stale screenshot manifest')
        if variant['width'] == 1200:
            total += variant['bytes']
check(4 <= len(manifest) <= 5, 'Homepage gallery must contain four or five selected screenshots')
check(total < 1_000_000, 'Screenshot payload exceeds 1 MB at 1200px')
for name in ('header.html', 'footer.html', 'BB_index.html', 'terms.html', '404.html'):
    check(any(n.tag == 'meta' and n.attrs.get('name') == 'robots' and 'noindex' in n.attrs.get('content', '') for n in nodes(ROOT / name)), f'Utility page must be noindex: {name}')
print(f'SEO checks passed: {len(urls)} canonical sitemap routes, static EN/UK, shared identities; {len(manifest)} 1200px screenshots: {total:,} bytes.')
