"""Check current acquisition copy, translations, metadata and local routes."""
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from html_tree import parse


def check(condition, message):
    if not condition:
        raise AssertionError(message)


stale = re.compile(r"early[ -]access|puzzle[ -]platformer|fairy[ -]tale puzzle|ранн\w* доступ|пазл[ -]платформ|LiveOps|invest in the", re.I)
paths = [ROOT / name for name in ("index.html", "uk/index.html", "about.html", "uk/about.html", "pillar_1.html", "uk/pillar_1.html")]
trees = {}
for path in paths:
    source = path.read_text(encoding="utf-8")
    tree = trees[path.name if path.parent == ROOT else "uk/" + path.name] = parse(source)
    nodes = list(tree.walk())
    check(not stale.search(source), f"{path}: stale current-game claim")
    check(sum(n.tag == "h1" for n in nodes) == 1, f"{path}: one H1 required")
    check(sum(n.tag == "main" for n in nodes) == 1, f"{path}: one main required")
    check(any(n.tag == "link" and n.attrs.get("rel") == "canonical" for n in nodes), f"{path}: canonical required")
    ids = [n.attrs["id"] for n in nodes if n.attrs.get("id")]
    check(len(ids) == len(set(ids)), f"{path}: duplicate ids")
    for node in nodes:
        if node.tag == "script" and node.attrs.get("type") == "application/ld+json":
            json.loads(node.text())
        for attr in ("href", "src", "poster", "data-src", "data-halloween-src", "data-halloween-poster"):
            href = node.attrs.get(attr, "")
            url = urlsplit(href)
            if not href or url.scheme or url.netloc:
                continue
            target = ROOT / unquote(url.path).lstrip("/") if url.path.startswith("/") else path.parent / unquote(url.path)
            if not url.path:
                target = path
            if target.is_dir():
                target /= "index.html"
            check(target.is_file(), f"{path}: missing {href}")
            if url.fragment and target == path:
                check(unquote(url.fragment) in ids, f"{path}: missing anchor {href}")

home = trees["index.html"]
for name in ("index.html", "uk/index.html"):
    gallery = trees[name].find("section", "home-showcase")
    images = [node for node in gallery.walk() if node.tag == "img"]
    check(4 <= len(images) <= 5, f"{name}: gallery must contain four or five selected screenshots")
    check(len({node.attrs["src"] for node in images}) == len(images), f"{name}: avoid duplicate gallery images")
    check(all(node.attrs.get("srcset") and node.attrs.get("alt") for node in images),
          f"{name}: gallery images need responsive variants and descriptive labels")
for name, prefix, badge, kind in (("index.html", "/", "New", "DevLog #8"),
                                 ("uk/index.html", "/uk/", "Нове", "Щоденник розробки #8")):
    teaser = trees[name].find("a", "home-teaser")
    check(teaser.attrs.get("href") == prefix + "lumen-grove-winter-event.html",
          f"{name}: latest teaser must open the localized winter DevLog")
    labels = [node.text().strip() for node in teaser.walk() if node.has_class("home-teaser-badge")]
    check(labels == [badge, kind], f"{name}: latest DevLog needs the localized New badge and issue number")
nodes = list(home.walk())
main = home.find("main")
check(not any(n.attrs.get("id") == "halloween" or n.has_class("home-halloween") for n in nodes),
      "finished Halloween spotlight must be removed from the homepage")
check(not any(n.has_class("home-roadmap") for n in nodes), "developer roadmap must be removed")
check(sum(n.has_class("home-feature") for n in nodes) == 6, "six player-facing features required")
hero = home.find("header", "home-hero")
check(hero.attrs.get("data-hero-event") == "auto" and hero.attrs.get("data-halloween-start") == "10-10" and
      hero.attrs.get("data-halloween-end") == "11-01" and hero.attrs.get("data-event-timezone") == "Europe/Kyiv",
      "hero must use the annual October 10–31 Halloween period in Kyiv time")
hero_links = [n for n in hero.walk() if n.tag == "a" and n.has_class("ui-button") and
              (n.has_class("play-cta") or n.attrs.get("href") == "#gameplay")]
check(len(hero_links) == 2 and "play.google.com/store/apps/details" in hero_links[0].attrs["href"] and hero_links[1].attrs["href"] == "#gameplay", "hero must lead to install and gameplay")
check(hero_links[0].has_class("ui-button--primary") and hero_links[1].has_class("ui-button--secondary"),
      "hero actions must use the common primary/secondary button pair")
faq = next(n for n in nodes if n.attrs.get("data-i18n") == "home_faq_a2").text()
check("Light" in faq and "Magic Oak" in faq and "fireflies" not in faq.lower(), "current Light-to-Oak loop required")
strings = json.loads((ROOT / "js/locales/ua.json").read_text(encoding="utf-8"))
for node in nodes:
    key = node.attrs.get("data-i18n") or node.attrs.get("data-i18n-content")
    if key:
        check(bool(strings.get(key)), f"missing Ukrainian key: {key}")
        check(not stale.search(strings[key]), f"stale Ukrainian key: {key}")
check("Світло" in strings["home_faq_a2"] and "Чарівному Дубу" in strings["home_faq_a2"], "Ukrainian loop must use Light and Magic Oak")
for name in ("about.html", "uk/about.html"):
    tree = trees[name]
    check(any(n.attrs.get("id") == "bogdan-kagitin" for n in tree.walk()), f"{name}: preserve founder anchor")
    for language, expected in (("en", "https://points.gs/about.html"), ("uk", "https://points.gs/uk/about.html")):
        check(any(n.tag == "link" and n.attrs.get("hreflang") == language and n.attrs.get("href") == expected for n in tree.walk()), f"{name}: language alternate missing")
print("Homepage checks passed: current EN/UK copy, Light loop, hero/event, About, metadata and local links.")
