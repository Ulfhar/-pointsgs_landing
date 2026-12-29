"""Check that Press Kit screenshot downloads are included in both media bundles."""
import hashlib
from pathlib import Path
import sys
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from html_tree import parse

page = parse((ROOT / 'press-kit.html').read_text(encoding='utf-8'))
winter = next(node for node in page.walk() if node.attrs.get('id') == 'winter-screenshots')
assert len([node for node in winter.walk() if node.has_class('press-screenshot')]) == 6
sources = set()
for node in page.walk():
    if node.tag != 'a' or 'download' not in node.attrs:
        continue
    url = urlsplit(node.attrs.get('href', ''))
    if not url.scheme and Path(url.path).suffix.lower() in {'.png', '.jpg', '.jpeg'}:
        source = ROOT / unquote(url.path).lstrip('/')
        assert source.is_file(), source
        sources.add(source)
source_digests = {hashlib.sha256(path.read_bytes()).digest() for path in sources}
assert len(sources) == 23

for name, videos in (('Lumen-Grove-Press-Images.zip', 0), ('Lumen-Grove-Press-Media.zip', 1)):
    path = ROOT / 'downloads' / name
    with zipfile.ZipFile(path) as archive:
        members = archive.namelist()
        assert len(members) == len(set(members))
        assert all(not Path(member).is_absolute() and '..' not in Path(member).parts for member in members)
        images = [member for member in members if Path(member).suffix.lower() in {'.png', '.jpg', '.jpeg'}]
        assert len(images) == 23
        assert len([member for member in members if member.endswith('.mp4')]) == videos
        archived_digests = {hashlib.sha256(archive.read(member)).digest() for member in images}
        assert source_digests == archived_digests, f'{name}: archive and download links differ'
    if videos:
        link = next(node for node in page.walk() if node.tag == 'a' and name in node.attrs.get('href', ''))
        assert urlsplit(link.attrs['href']).query == 'v=' + hashlib.sha256(path.read_bytes()).hexdigest()[:12]
        assert f'{path.stat().st_size / 1_000_000:.1f} MB' in page.text()
assert '23 images + gameplay video' in page.text()
print('Press media checks passed: six winter cards; 23 downloadable images match both bundles; archive sizes and versions are current.')
