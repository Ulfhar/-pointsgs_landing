# PointsGS Website

This repository contains the source code for the PointsGS landing page.

Build the complete static site with `python tools/build_site.py --modified-date YYYY-MM-DD`.
This rebuilds the EN/UK blog, Partnerships page, homepage languages, shared navigation,
press metadata and sitemap. Use the date of the actual content change; unchanged
pages retain their sitemap dates. Analytics and shared asset versions are synchronized automatically.

Edit the homepage in `templates/home.html`, Ukrainian strings in `js/locales/ua.json`,
and shared identities in `tools/seo_data.py`. `index.html` and `uk/index.html` are generated.
Homepage review excerpts live in `data/home-reviews.json`. They are curated English
translations from Google Play Brazil, refreshed manually; keep names, scores and dates accurate.
Shared header/footer fragments have `noindex` for their own URLs; builders remove
that directive before embedding them. Do not restore runtime `fetch()` for navigation.

After changing original screenshots, install Pillow and run
`python tools/optimize_home_images.py` before rebuilding. Original PNGs remain available;
the homepage uses responsive WebP variants. The social card preserves the full artwork
on a 1200×630 background.

Validate with `python tests/check_seo.py` plus the existing homepage, blog, Partnerships
and analytics checks. GitHub Pages domain settings are separate from the source:
Enforce HTTPS was enabled on 2026-11-27. The GoDaddy `www` CNAME was corrected to
`ulfhar.github.io` on the same date and validated by GitHub's DNS health check.
The custom domain remains `points.gs`; TLS certificate provisioning was restarted
to include `www`. Check all four HTTP/HTTPS and
apex/www variants; the final destination must be `https://points.gs/`.

Shared UI buttons: use `css/buttons.css` and follow [the button rules](docs/buttons.md). Keep page-specific CSS limited to layout; do not introduce another button theme.

Analytics: see [events, GA4 setup, campaign links, and Search Console](docs/analytics.md).

© PointsGS. All rights reserved.

The contents of this website, including HTML, CSS, JavaScript, images, and all related assets, are protected by copyright and may not be copied, reproduced, or distributed without express written permission from PointsGS.

Unauthorized use, reproduction, or distribution of this website's content is strictly prohibited.

If you have questions or need to contact us for collaboration, please email us at: info@points.gs

