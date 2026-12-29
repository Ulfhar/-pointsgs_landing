"""Generate responsive homepage screenshots and a 1200x630 social card.

Requires Pillow; originals are retained for future exports.
"""
import json
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'images/homePage_images'


def build():
    images = []
    selection = json.loads((ROOT / 'data/home-gallery.json').read_text(encoding='utf-8'))
    for entry in selection:
        source = ROOT / entry['original']
        with Image.open(source) as original:
            image = ImageOps.exif_transpose(original).convert('RGB')
            variants = []
            for width in (480, 800, 1200, 1600):
                if width > image.width:
                    continue
                path = FOLDER / f'gallery-{source.stem}-{width}.webp'
                resized = image.resize((width, round(image.height * width / image.width)), Image.Resampling.LANCZOS)
                resized.save(path, 'WEBP', quality=82, method=6)
                variants.append({'src': path.relative_to(ROOT).as_posix(), 'width': width, 'bytes': path.stat().st_size})
            images.append({'original': source.relative_to(ROOT).as_posix(), 'alt': entry['alt'], 'width': image.width,
                           'height': image.height, 'variants': variants})
    with Image.open(ROOT / 'images/cozy-game-article-images/cozy-banner.png') as original:
        # Letterbox the complete artwork rather than cutting away the forest.
        card = ImageOps.pad(original.convert('RGB'), (1200, 630), color='#040a12')
        card.save(FOLDER / 'lumen-grove-social.jpg', quality=88, optimize=True)
    (FOLDER / 'screenshots.json').write_text(json.dumps(images, indent=2) + '\n', encoding='utf-8')
    print(f'Built {len(images)} responsive screenshot sets and the social card')


if __name__ == '__main__':
    build()
