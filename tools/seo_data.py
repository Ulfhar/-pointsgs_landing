"""Shared public identities and safe, build-time navigation fragments."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://points.gs'
GAME_ID = SITE + '/#lumen-grove'
PERSON_ID = SITE + '/about.html#bogdan-kagitin'
STORE = 'https://play.google.com/store/apps/details?id=comPointsGameForge.FarFarForest'
SOCIAL_IMAGE = SITE + '/images/homePage_images/lumen-grove-social.jpg'


def fragment(name):
    # The public fragment URLs are noindex; never copy that directive into pages.
    source = (ROOT / (name + '.html')).read_text(encoding='utf-8')
    return re.sub(r'<meta\b[^>]*name="robots"[^>]*>\s*', '', source, flags=re.I)


def organization(site_url=SITE):
    return {'@type': 'Organization', '@id': site_url + '/#organization',
            'name': 'Points Game Studio', 'alternateName': 'Points.GS',
            'url': site_url + '/', 'email': 'info@points.gs',
            'logo': {'@type': 'ImageObject', 'url': site_url + '/images/new_logo_points.png'},
            'founder': {'@id': PERSON_ID},
            'sameAs': ['https://www.linkedin.com/company/points-gs/']}


def person():
    return {'@type': 'Person', '@id': PERSON_ID, 'name': 'Bogdan Kagitin',
            'url': 'https://www.linkedin.com/in/bogdan-kagitin-84bb06127/', 'jobTitle': 'Game Developer',
            'worksFor': {'@id': SITE + '/#organization'},
            'sameAs': ['https://www.linkedin.com/in/bogdan-kagitin-84bb06127/']}


def game():
    return {'@type': ['VideoGame', 'MobileApplication'], '@id': GAME_ID,
            'name': 'Lumen Grove: Cozy Forest Farm', 'alternateName': 'Lumen Grove',
            'description': 'A cozy forest farming and restoration game by Points.GS. '
                           'Grow plants, decorate your grove and help woodland residents bring Light to the Magic Oak.',
            'url': SITE + '/', 'installUrl': STORE, 'sameAs': [STORE, 'https://x.com/Lumen_Grove',
                'https://www.youtube.com/@Lumen_Grove', 'https://www.tiktok.com/@lumen_grove'],
            'image': SOCIAL_IMAGE, 'operatingSystem': 'Android', 'gamePlatform': 'Android',
            'applicationCategory': 'GameApplication', 'genre': ['Simulation', 'Farming', 'Casual'],
            'isAccessibleForFree': True, 'inLanguage': ['en', 'uk'],
            'offers': {'@type': 'Offer', 'price': 0, 'priceCurrency': 'USD', 'url': STORE},
            'author': {'@id': PERSON_ID}, 'publisher': {'@id': SITE + '/#organization'}}


def website():
    return {'@type': 'WebSite', '@id': SITE + '/#website', 'url': SITE + '/',
            'name': 'Points.GS', 'alternateName': 'Points Game Studio',
            'inLanguage': ['en', 'uk'], 'publisher': {'@id': SITE + '/#organization'}}


def jsonld(graph):
    return json.dumps({'@context': 'https://schema.org', '@graph': graph},
                      ensure_ascii=False).replace('</', '<\\/')
