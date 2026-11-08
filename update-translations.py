#!/usr/bin/env python3
"""
Copies the text in i18n/en.json and i18n/ar.json into every page of the site.

When the site runs on a web server, the pages read i18n/en.json and i18n/ar.json
directly, so a text change shows up as soon as the JSON file is uploaded.
Each page also carries its own copy of the text, so it still works when opened
straight from a folder on your computer. Run this script after editing the JSON
files to refresh those copies:

    python3 update-translations.py

It only needs Python 3 (no extra packages) and must sit next to the .html files.
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
BLOCK = re.compile(r'(<script type="application/json" id="i18n-data">)(.*?)(</script>)', re.S)


def flatten(nested):
    """{"home": {"title": "x"}} -> {"home.title": "x"}"""
    flat = {}
    for group, items in nested.items():
        if isinstance(items, dict):
            for key, value in items.items():
                flat[f'{group}.{key}'] = value
    return flat


def groups_used(html):
    keys = set(re.findall(r'data-i18n="([^"]+)"', html))
    for attr in re.findall(r'data-i18n-attr="([^"]+)"', html):
        keys.update(pair.split(':', 1)[1] for pair in attr.split(';') if ':' in pair)
    return {k.split('.', 1)[0] for k in keys} | {'common'}


def payload(html, en, ar):
    groups = groups_used(html)
    pick = lambda d: {k: v for k, v in d.items() if k.split('.', 1)[0] in groups}
    data = json.dumps({'en': pick(en), 'ar': pick(ar)}, ensure_ascii=False, separators=(',', ':'))
    return data.replace('</', '<\\/')


def embed(html, en, ar):
    if not BLOCK.search(html):
        raise ValueError('translation block not found')
    data = payload(html, en, ar)
    return BLOCK.sub(lambda m: m.group(1) + data + m.group(3), html, count=1)


def main(folder=HERE):
    folder = pathlib.Path(folder)
    en = flatten(json.loads((folder / 'i18n' / 'en.json').read_text(encoding='utf-8')))
    ar = flatten(json.loads((folder / 'i18n' / 'ar.json').read_text(encoding='utf-8')))
    missing = [k for k in en if k not in ar]
    for page in sorted(folder.glob('*.html')):
        html = page.read_text(encoding='utf-8')
        if 'id="i18n-data"' not in html:
            continue
        page.write_text(embed(html, en, ar), encoding='utf-8')
        print('updated', page.name)
    if missing:
        print(f'\nNote: {len(missing)} text(s) have no Arabic yet, so they show in English:')
        for k in missing:
            print('  ', k)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else HERE)
