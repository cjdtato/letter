#!/usr/bin/env python3
"""
Prepare photos for the site: resize, make thumbnails, write photos.json.

Usage:   python prepare_photos.py  RAW_FOLDER  SITE_FOLDER
Needs:   pip install pillow

RAW_FOLDER layout (your original photos, any file names):
    RAW_FOLDER/*.jpg                 -> the main collage

Anything with "wedding" in its file or folder name is skipped.
Originals are never touched. Output goes to SITE_FOLDER/photos and
SITE_FOLDER/photos.json (put index.html in SITE_FOLDER and deploy it).
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageOps

FULL, THUMB = 1600, 640
EXTS = {'.jpg', '.jpeg', '.png', '.webp'}

def images(folder):
    return sorted(p for p in folder.iterdir()
                  if p.is_file() and p.suffix.lower() in EXTS and 'wedding' not in p.name.lower())

def process(src, out_dir, name):
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    w, h = im.size
    (out_dir / 'thumbs').mkdir(parents=True, exist_ok=True)
    full = im.copy(); full.thumbnail((FULL, FULL)); full.save(out_dir / f'{name}.jpg', quality=82, optimize=True)
    th = im.copy(); th.thumbnail((THUMB, THUMB)); th.save(out_dir / 'thumbs' / f'{name}.jpg', quality=78, optimize=True)
    rel = out_dir.relative_to(SITE).as_posix()
    return {'src': f'{rel}/{name}.jpg', 'thumb': f'{rel}/thumbs/{name}.jpg', 'w': w, 'h': h}

def main():
    global SITE
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    raw, SITE = Path(sys.argv[1]), Path(sys.argv[2])
    manifest = {'photos': []}
    for n, p in enumerate(images(raw), 1):
        manifest['photos'].append(process(p, SITE / 'photos', f'{n:03d}'))
    (SITE / 'photos.json').write_text(json.dumps(manifest, indent=1))
    print(f"{len(manifest['photos'])} photos -> {SITE}/photos.json")

if __name__ == '__main__':
    main()
