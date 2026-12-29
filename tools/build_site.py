"""Build crawlable homepage languages, shared navigation and SEO metadata.

Run: python tools/build_site.py --modified-date YYYY-MM-DD
Screenshots are prepared separately with optimize_home_images.py (Pillow).
"""
import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from datetime import date
from html import escape
from urllib.parse import urlsplit

import build_blog
import build_partners
import sync_analytics
from html_tree import Node, parse, set_text
from seo_data import ROOT, SITE, STORE, SOCIAL_IMAGE, fragment, game, organization, person, website, jsonld


def write(path, source):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding='utf-8') != source:
        path.write_text(source, encoding='utf-8', newline='\n')


def root_url(value):
    if not value or value.startswith(('#', '/')) or urlsplit(value).scheme:
        return value
    return '/' + value


def version_assets(tree):
    for node in tree.walk():
        for attr in ('src', 'href'):
            value = node.attrs.get(attr, '')
            parts = urlsplit(value)
            if value.startswith('/') and not parts.netloc and parts.path.endswith(('.css', '.js')):
                path = ROOT / parts.path.lstrip('/')
                node.attrs[attr] = parts.path + '?v=' + hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def home(language):
    canonical = SITE + ('/uk/' if language == 'uk' else '/')
    media = json.loads((ROOT / 'blog/media.json').read_text(encoding='utf-8'))
    header, footer = build_blog.header_footer(language, 'index', media, [])
    graph = [organization(), person(), game(), website(),
             {'@type': 'WebPage', '@id': canonical + '#webpage', 'url': canonical,
              'name': 'Lumen Grove: Cozy Forest Farm', 'inLanguage': language,
              'isPartOf': {'@id': SITE + '/#website'}, 'mainEntity': {'@id': SITE + '/#lumen-grove'}}]
    replacements = {'HEADER': header, 'FOOTER': footer, 'LANGUAGE': language,
                    'CANONICAL': canonical, 'OG_LOCALE': 'uk_UA' if language == 'uk' else 'en_US',
                    'SCHEMA': jsonld(graph)}
    source = (ROOT / 'templates/home.html').read_text(encoding='utf-8')
    reviews = json.loads((ROOT / 'data/home-reviews.json').read_text(encoding='utf-8'))
    replacements['REVIEWS'] = '\n'.join(
        '<a class="home-review swiper-slide" href="' + escape(STORE, quote=True) + '" '
        'target="_blank" rel="noopener noreferrer" data-analytics-location="reviews">'
        '<div class="home-review-stars" role="img" aria-label="' + str(review['rating']) + ' / 5">'
        '<span aria-hidden="true">' + '★' * review['rating'] + '</span></div>'
        '<blockquote lang="en"><p>“' + escape(review['text']) + '”</p></blockquote>'
        '<span class="home-review-author">' + escape(review['author']) + '</span></a>'
        for review in reviews['reviews'])
    for key, value in replacements.items():
        source = source.replace('{{' + key + '}}', value)
    tree = parse(source)
    strings = json.loads((ROOT / 'js/locales/ua.json').read_text(encoding='utf-8'))
    screenshots = json.loads((ROOT / 'images/homePage_images/screenshots.json').read_text(encoding='utf-8'))
    for node in tree.walk():
        if node.tag == 'html':
            node.attrs['lang'] = language
        if language == 'uk':
            key = node.attrs.get('data-i18n')
            if key:
                value = strings[key]
                node.children = parse(value).children if re.search(r'<[a-z][\s\S]*?>', value, re.I) else [Node(data=escape(value))]
            for attr, key_attr in (('content', 'data-i18n-content'), ('aria-label', 'data-i18n-aria-label')):
                if node.attrs.get(key_attr):
                    node.attrs[attr] = strings[node.attrs[key_attr]]
            if node.tag == 'iframe':
                node.attrs['title'] = 'Lumen Grove — відео ігрового процесу'
            labels = {'Next screenshot': 'Наступний скриншот', 'Previous screenshot': 'Попередній скриншот'}
            if node.attrs.get('aria-label') in labels:
                node.attrs['aria-label'] = labels[node.attrs['aria-label']]
        page = node.attrs.get('data-locale-page')
        if page:
            node.attrs['href'] = ('/uk/' if language == 'uk' else '/') + page
        if node.attrs.get('id') in ('switch-to-en', 'switch-to-ua'):
            target = 'en' if node.attrs['id'] == 'switch-to-en' else 'uk'
            node.attrs['href'] = '/uk/' if target == 'uk' else '/'
        for attr in ('src', 'href', 'poster', 'data-src', 'data-halloween-src', 'data-halloween-poster', 'data-full-src'):
            if node.attrs.get(attr):
                # Shared blog navigation has ../ URLs on Ukrainian pages.
                value = node.attrs[attr]
                if value.startswith('../'):
                    value = value[3:]
                node.attrs[attr] = root_url(value)
        if node.attrs.get('srcset'):
            node.attrs['srcset'] = ', '.join(root_url(part.strip().split()[0].removeprefix('../')) + ' ' + part.strip().split()[1]
                                                    for part in node.attrs['srcset'].split(','))
        if node.tag == 'img':
            shot = next((entry for entry in screenshots if node.attrs.get('src') == '/' + entry['original']), None)
            if shot:
                variants = shot['variants']
                node.attrs.update(src='/' + next(v['src'] for v in variants if v['width'] == 800),
                    srcset=', '.join('/' + v['src'] + ' ' + str(v['width']) + 'w' for v in variants),
                    sizes='(max-width: 767px) calc(100vw - 40px), (max-width: 1200px) 80vw, 960px',
                    width=str(shot['width']), height=str(shot['height']), decoding='async')
                number = screenshots.index(shot) + 1
                node.attrs['alt'] = shot.get('alt', {}).get(language) or (
                    f'Lumen Grove — скриншот лісової ферми {number}' if language == 'uk'
                    else f'Lumen Grove forest farming gameplay screenshot {number}')
    version_assets(tree)
    return tree.html()


def embed_shared(source, name, markup):
    start, end = f'<!-- SHARED_{name.upper()}_START -->', f'<!-- SHARED_{name.upper()}_END -->'
    block = start + '\n' + markup + '\n' + end
    if start in source:
        return re.sub(re.escape(start) + r'[\s\S]*?' + re.escape(end), lambda _: block, source, count=1)
    pattern = r'<div id="' + name + r'-placeholder"></div>\s*<script>\s*fetch\([\s\S]*?</script>'
    return re.sub(pattern, lambda _: block, source, count=1)


def standalone_pages():
    header, footer = fragment('header'), fragment('footer')
    for name in ('fff_pp.html', 'fff_terms.html', 'news_2.html', 'news_3.html', 'news_4.html', 'BB_index.html'):
        path = ROOT / name
        source = path.read_text(encoding='utf-8')
        source = embed_shared(embed_shared(source, 'header', header), 'footer', footer)
        if name.startswith('fff_') and 'rel="canonical"' not in source:
            source = source.replace('</head>', f'    <link rel="canonical" href="{SITE}/{name}">\n</head>')
        if name == 'BB_index.html':
            source = source.replace('</head>', '    <meta name="robots" content="noindex, follow">\n</head>') if 'name="robots"' not in source else source
            source = source.replace('href="features.html"', 'href="/#main-content"').replace('href="gallery.html"', 'href="/"')
        write(path, source)
    path = ROOT / 'press-kit.html'
    source = path.read_text(encoding='utf-8')
    source = source.replace('content="noindex, follow"', 'content="index, follow, max-image-preview:large"')
    if 'rel="canonical"' not in source:
        metadata = f'''    <link rel="canonical" href="{SITE}/press-kit.html">
    <meta property="og:title" content="Lumen Grove: Cozy Forest Farm — Official Press Kit">
    <meta property="og:description" content="Official Lumen Grove game facts, screenshots, artwork, gameplay and press contacts from Points.GS.">
    <meta property="og:url" content="{SITE}/press-kit.html">
    <meta property="og:type" content="website">
    <meta property="og:site_name" content="Points.GS">
    <meta property="og:image" content="{SOCIAL_IMAGE}">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:image" content="{SOCIAL_IMAGE}">
'''
        source = source.replace('</head>', metadata + '</head>')
    schema = '<script type="application/ld+json">' + jsonld([organization(), person(), game(),
        {'@type': 'WebPage', 'url': SITE + '/press-kit.html', 'name': 'Lumen Grove — Official Press Kit',
         'about': {'@id': SITE + '/#lumen-grove'}, 'inLanguage': 'en'}]) + '</script>'
    if '<!-- PRESS_SCHEMA -->' in source:
        source = re.sub(r'<!-- PRESS_SCHEMA -->[\s\S]*?</script>', lambda _: '<!-- PRESS_SCHEMA -->' + schema, source, count=1)
    else:
        source = source.replace('</head>', '<!-- PRESS_SCHEMA -->' + schema + '\n</head>')
    press_footer = footer.replace('mailto:info@points.gs', 'mailto:bogdan@points.gs').replace('>info@points.gs<', '>bogdan@points.gs<')
    press_footer = press_footer.replace('https://www.linkedin.com/company/points-gs/', 'https://www.linkedin.com/company/107643943')
    if '<!-- SHARED_FOOTER_START -->' not in source:
        source = re.sub(r'<div id="footer-placeholder">[\s\S]*?</div>\s*</div>',
                        lambda _: '<!-- SHARED_FOOTER_START -->\n' + press_footer + '\n<!-- SHARED_FOOTER_END -->', source, count=1)
    else:
        source = embed_shared(source, 'footer', press_footer)
    source = re.sub(r"\n\s*fetch\('footer\.html[^\n]*[\s\S]*?\.catch\(\(\) => \{ /\* Keep the readable contact fallback\. \*/ \}\);", '', source, count=1)
    source = source.replace('Great Oak', 'Magic Oak')
    write(path, source)
    # Replace inconsistent descriptions of the same entities on the About pages.
    for name in ('about.html', 'uk/about.html'):
        path = ROOT / name
        source = path.read_text(encoding='utf-8')
        def update(match):
            graph = json.loads(match.group(1))
            graph['@graph'] = [organization() if n.get('@type') == 'Organization' else
                              person() if n.get('@type') == 'Person' else
                              game() if n.get('@id') == SITE + '/#lumen-grove' else n for n in graph['@graph']]
            return '<script type="application/ld+json">' + json.dumps(graph, ensure_ascii=False).replace('</', '<\\/') + '</script>'
        source = re.sub(r'<script type="application/ld\+json">([\s\S]*?)</script>', update, source)
        write(path, source)


def redirect(name, target):
    write(ROOT / name, f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex, follow">
<title>Continue to Points.GS</title><link rel="canonical" href="{SITE}{target}">
<meta http-equiv="refresh" content="0;url={target}"></head>
<body><p><a href="{target}">Continue to Points.GS</a></p></body></html>
''')


def build(modified_date):
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    previous_dates = {entry.find(ns + 'loc').text: entry.findtext(ns + 'lastmod')
                      for entry in ET.parse(ROOT / 'sitemap.xml').getroot()}
    before = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in ROOT.rglob('*.html') if '.tmp' not in p.parts and '.git' not in p.parts}
    build_blog.build(modified_date)
    build_partners.build()
    write(ROOT / 'index.html', home('en'))
    write(ROOT / 'uk/index.html', home('uk'))
    standalone_pages()
    redirect('terms.html', '/fff_terms.html')
    write(ROOT / '404.html', '''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, follow"><title>Page not found | Points.GS</title>
<link rel="icon" href="/images/favicon_points.png"><link rel="stylesheet" href="/css/buttons.css">
<style>body{margin:0;background:#040a12;color:#fff;font:1.125rem/1.6 system-ui,sans-serif;min-height:100vh;display:grid;place-items:center}main{max-width:38rem;padding:2rem}h1{line-height:1.2;font-size:2.5rem}p{color:#cad9de}nav{display:flex;gap:1rem;flex-wrap:wrap;margin-top:2rem}a{color:#b0e7de}</style>
</head><body><main><p>POINTS.GS · 404</p><h1>This path has grown over.</h1>
<p>The page you are looking for could not be found. Return to Lumen Grove or explore the blog.</p>
<p lang="uk">Сторінку не знайдено. Поверніться до Lumen Grove або завітайте до блогу.</p>
<nav aria-label="Find your way"><a class="ui-button ui-button--primary" href="/">Lumen Grove</a><a class="ui-button ui-button--secondary" href="/uk/" lang="uk">Українською</a><a class="ui-button ui-button--secondary" href="/devlog.html">Blog</a></nav>
</main></body></html>
''')
    # Normalize existing home links without changing fragment IDs or campaigns.
    for folder in (ROOT, ROOT / 'uk', ROOT / 'partners'):
        for path in folder.glob('*.html'):
            if path.name in ('header.html', 'footer.html'):
                continue
            source = path.read_text(encoding='utf-8')
            target = '/uk/' if folder == ROOT / 'uk' else '/'
            source = re.sub(r'href="(?:\.\./)?index\.html([#?][^"]*)?"',
                            lambda m: 'href="' + target + (m.group(1) or '') + '"', source)
            source = re.sub(r'href="/index\.html([#?][^"]*)?"', lambda m: 'href="/' + (m.group(1) or '') + '"', source)
            source = source.replace('href="partners/"', 'href="/partners/"')
            write(path, source)
    # Compare the final delivered files, including analytics synchronization,
    # rather than temporary outputs written by individual builders.
    for path in sync_analytics.page_paths():
        sync_analytics.sync_page(path)
    sitemap = ET.parse(ROOT / 'sitemap.xml')
    for entry in sitemap.getroot():
        relative = entry.find(ns + 'loc').text.removeprefix(SITE + '/')
        path = ROOT / (relative + 'index.html' if not relative or relative.endswith('/') else relative)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lastmod = entry.find(ns + 'lastmod')
        changed = digest != before.get(path.relative_to(ROOT).as_posix())
        stamp = modified_date if changed else previous_dates.get(entry.find(ns + 'loc').text)
        if stamp:
            if lastmod is None:
                lastmod = ET.SubElement(entry, ns + 'lastmod')
            lastmod.text = stamp
    ET.indent(sitemap, space='  ')
    sitemap.write(ROOT / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    print('Built static EN/UK homepage, navigation, press kit, identities and sitemap')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--modified-date', default=date.today().isoformat())
    args = parser.parse_args()
    date.fromisoformat(args.modified_date)
    build(args.modified_date)
