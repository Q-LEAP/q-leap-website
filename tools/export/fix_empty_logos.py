"""Fill the empty header logo anchors left by the WordPress export.

The export kept <a class="sc_layouts_logo ..."></a> without its <img> in some
header layouts (white header of training, job, portfolio and privacy pages),
so those headers showed no logo at all. We put back the dark Q-Leap logo, the
one the Organization JSON-LD already declares. Idempotent.
Usage: python3 tools/export/fix_empty_logos.py [files...]  (default: whole site)
"""
import os, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOGO = 'assets/images/2023/03/QLEAP_01-logo-2.png'
EMPTY = re.compile(r'(<a href="([^"]*)"\s+class="sc_layouts_logo sc_layouts_logo_default[^"]*"\s*>)(\s*)(</a>)')

def prefix(path):
    depth = len(path.relative_to(ROOT).parts) - 1
    return '../' * depth

def fix(path):
    text = path.read_text(encoding='utf-8')
    def img(match):
        # The anchor links to the site root, so its href is the path prefix;
        # templates in tools/ rely on this since their own depth means nothing.
        href = match.group(2)
        root = '' if href in ('./', '#') else href if re.fullmatch(r'(\.\./)+', href) else prefix(path)
        return (match.group(1) + f'<img class="logo_image" src="{root}{LOGO}" '
                'alt="Q-Leap" width="1382" height="414">' + match.group(4))
    new, count = EMPTY.subn(img, text)
    if count:
        path.write_text(new, encoding='utf-8')
    return count

if __name__ == '__main__':
    targets = [pathlib.Path(a).resolve() for a in sys.argv[1:]] or [
        p for p in ROOT.rglob('*.html')
        if not ({'.git', 'node_modules', 'tools'} & set(p.relative_to(ROOT).parts))]
    total = sum(fix(p) for p in targets)
    print(f'{total} logo(s) restored')
