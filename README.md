# csiatelier.com

The official website of CSI Atelier. A static site: `src/build.py` turns the content in `src/` into finished pages in `docs/`.

| Folder | Holds |
|---|---|
| `src/content/works.json` | The catalogue, one entry per work |
| `src/content/series.json` | Series descriptions |
| `src/content/exhibitions.json`, `essays.json`, `press.json`, `placements.json` | Future sections. An empty list publishes nothing |
| `src/content/redirects.json` | Changed addresses, as `{"old/path": "new/path"}` |
| `src/photographs/` | Artwork photographs, JPEG |
| `src/assets/` | Fonts, styles, script, logo |
| `docs/` | The published site. Never edit by hand |

## Add an artwork
1. Remove location and camera data from the photographs, then save them in `src/photographs/`:
   `csi-atelier-transmission-03-original-acrylic.jpg` (the whole painting, straightened, nothing cropped), `csi-atelier-transmission-03-detail.jpg`, `csi-atelier-transmission-03-installation.jpg`. Use 3000 px or more on the long side.
2. Copy an entry in `src/content/works.json` and change every field.
   - `height_in`, `width_in`, `height_cm`, `width_cm`: height is always the vertical side as the work hangs. Sizes are shown height × width everywhere. The build stops if the photograph's shape disagrees.
   - `year`, `reference`: leave `null` until verified. They then stay off the site.
   - `status`: `available` shows "Available by inquiry". `private` shows "Private collection" and removes the inquiry link.
   - `alt`: describe what the photograph shows.
   - `seo_title`, `seo_description`: unique to the work, description under 160 characters, no availability.
3. For a new series, add its description to `series.json`.
4. Build. The page, catalogue, scale comparison, inquiry list, sitemap and sharing image all come from that entry.

A view may be captioned as an installation only if it is a real one. Otherwise caption it "Digital installation study".

## Add an exhibition, essay, press item or placement
Only real, confirmed ones. Add an entry to the matching list:

    {"slug": "short-name", "title": "Title", "date": "2027-05-01", "summary": "One sentence.",
     "image": null, "image_alt": "", "body": ["First paragraph.", "Second paragraph."]}

`image` is a file name from `src/photographs/` without `.jpg`. The section and its footer link appear with the first entry.

## Build and publish
    pip install pillow               # once
    python3 src/build.py --staging   # review copy, hidden from search engines
    python3 src/build.py             # live site

Review the staging copy first. Then build the live site, commit `src/` and `docs/` together, and push. GitHub Pages serves `main`, folder `/docs`. The inquiry form address is `FORM` in `src/build.py`; the live build refuses to run without it.

## Never commit
- Passwords, keys or private records.
- Certificates of authenticity or provenance documents.
- Anything that identifies the artist: names, portraits, studio views, addresses, or photographs with location data. The build strips hidden data from the published images, but the files in `src/photographs/` are public too.

Commit as `CSI-Atelier <374868880+CSI-Atelier@users.noreply.github.com>`. The only name on the site is Karina Marchetti, Directrice.
