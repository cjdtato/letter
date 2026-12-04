# For Mommy Barbie ♥

Static site, ready for Netlify. No build step.

```
public/            <- this is what Netlify publishes
  index.html       the whole site (edit the C = {...} block near the bottom)
  happy-birthday-v2.mp3        slow piano "Happy Birthday" (made by tools/make_piano.py); swap in your own song any time
  photos/          optimized photos + thumbnails (generated)
  photos.json      photo list (generated)
tools/prepare_photos.py
raw/               your original photos (not deployed)
netlify.toml
```

## 1. Add photos
Put originals in `raw/`:
```
raw/*.jpg                    the collage
```
Then run (needs `pip install pillow`):
```
python tools/prepare_photos.py raw public
```
This resizes the photos, makes thumbnails, and writes `public/photos.json`.
Anything with "wedding" in a file or folder name is skipped. Originals are
never changed. HEIC (iPhone) photos must be converted to JPG first.

## 2. Deploy on Netlify
**Git:** push this folder to GitHub, then Netlify > Add new site > Import
from Git. Netlify reads `netlify.toml`, so leave the build command empty and
the publish directory as `public`.

**Drag and drop:** drag the `public` folder onto app.netlify.com/drop.

Commit `public/photos` and `public/photos.json` after running the script,
since Netlify does not run it.

## 3. Make it yours
- Letter, names and captions: edit the `C = {...}` block near the bottom of `public/index.html`. The letter there is a draft, so rewrite it in your own words.
- Song: `public/happy-birthday-v2.mp3` plays automatically on the first tap (opening the envelope) and loops forever. There is no music button.
- The page is set to `noindex`, so search engines won't list it. Share the link only with her.
