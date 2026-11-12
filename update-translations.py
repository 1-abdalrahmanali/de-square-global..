
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
BLOCK = re.compile(r'(/\*I18N-DATA\*/)(.*?)(/\*END-I18N-DATA\*/)', re.S)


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


def embed(js, html, en, ar):
    """Replace the text copy inside a page's .js file (keys are read from its .html)."""
    if not BLOCK.search(js):
        raise ValueError('translation block not found')
    data = payload(html, en, ar)
    return BLOCK.sub(lambda m: m.group(1) + data + m.group(3), js, count=1)


def main(folder=HERE):
    folder = pathlib.Path(folder)
    en = flatten(json.loads((folder / 'i18n' / 'en.json').read_text(encoding='utf-8')))
    ar = flatten(json.loads((folder / 'i18n' / 'ar.json').read_text(encoding='utf-8')))
    missing = [k for k in en if k not in ar]
    for page in sorted(folder.glob('*.html')):
        html = page.read_text(encoding='utf-8')
        if '/*I18N-DATA*/' not in html:
            continue
        page.write_text(embed(html, html, en, ar), encoding='utf-8')
        print('updated', page.name)
    if missing:
        print(f'\nNote: {len(missing)} text(s) have no Arabic yet, so they show in English:')
        for k in missing:
            print('  ', k)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else HERE)
