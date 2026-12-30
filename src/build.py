"""index.html from src/privacy.md (the text the app itself shows), word for word, lettered in Thmanyah.

Thmanyah's licence forbids hosting its font files, so no font is published: every word is drawn here as an SVG
outline, with the real text beside it for screen readers. Needs uharfbuzz, fonttools and the app's Fonts folder.
The leaf images are the app's own canopy (Design/Leafage.swift), drawn once for a wide screen.
BAYYINA_APP=<the app's source folder> python3 src/build.py
"""
import html, os, re
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

root = Path(__file__).resolve().parents[1]
APP = Path(os.environ['BAYYINA_APP'])
FACES = {'h': 'thmanyahserifdisplay-Bold', 't': 'thmanyahseriftext-Regular', 's': 'thmanyahsans-Medium'}
fonts, defs = {}, {}
for key, name in FACES.items():
    path = APP / f'Fonts/{name}.otf'
    face = hb.Face(hb.Blob.from_file_path(str(path)))
    tt = TTFont(path)
    fonts[key] = (hb.Font(face), face.upem, tt.getGlyphSet(), tt.getGlyphOrder())


def word(key, token):
    font, upem, glyphs, order = fonts[key]
    x, pen, ink = 0, SVGPathPen(None, lambda v: str(round(v))), BoundsPen(None)
    # Latin and digits run the other way, so they are shaped apart; the pieces then sit right to left.
    for run in reversed([r for r in re.split(r'([A-Za-z](?:[A-Za-z.]*[A-Za-z])?|[٠-٩]+)', token) if r]):
        buf = hb.Buffer(); buf.add_str(run); buf.guess_segment_properties()
        buf.direction = 'ltr' if re.match(r'[A-Za-z٠-٩]', run) else 'rtl'   # a lone » after a Latin word must still be mirrored
        hb.shape(font, buf, {'swsh': True} if key == 'h' else {})
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            assert info.codepoint, (FACES[key], run)   # a missing letter must stop the build
            # font y goes up, SVG's down. One path to a word: no table of letters is published.
            for out in (pen, ink):
                glyphs[order[info.codepoint]].draw(TransformPen(out, (1, 0, 0, -1, x + pos.x_offset, -pos.y_offset)))
            x += pos.x_advance
    # A tail such as ر's runs past its advance: the box takes it in, so the next word keeps its distance.
    left, right = min(0, round(ink.bounds[0])), max(x, round(ink.bounds[2]))
    return f'<svg viewBox="{left} {-upem} {right - left} {upem * 1.5:.0f}" style="width:{(right - left) / upem:.3f}em"><path d="{pen.getCommands()}"/></svg>'


def draw(key, text):
    font, upem = fonts[key][:2]
    space = font.get_glyph_h_advance(font.get_nominal_glyph(32)) / upem
    return (f'<span class="sr-only">{html.escape(text)}</span><span aria-hidden="true" class="drawn" style="column-gap:{space:.3f}em">'
            + ''.join(word(key, t) for t in text.split()) + '</span>')


# The app's mark, its own layers in its own colors.
A = APP / 'AppIcon.icon/Assets'
layer = lambda n, c: ''.join(f'<path d="{d}" fill="{c}"/>' for d in re.findall(r'<path[^>]*?\sd="([^"]+)"', (A / f'{n}.svg').read_text()))
letter = re.sub(r'^.*?<svg[^>]*>|</svg>\s*$', '', (A / 'letter.svg').read_text(), flags=re.S).replace('black', '#22392C')
(root / 'assets/icon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><rect width="1024" height="1024" fill="#EEEFE3"/>'
    + layer('leaves-3', '#628761') + layer('leaves-2', '#4A6B4C') + layer('leaves-1', '#35543F') + letter + '</svg>')

updated, stops, sections = '', [], []
for line in (root / 'src/privacy.md').read_text().splitlines():
    if line.startswith('آخر تحديث'): updated = line
    elif line.startswith('- '): stops.append([p.strip() for p in line[2:].split('|')][1:])
    elif line.startswith('## '): sections.append([line[3:], []])
    elif line.strip() and sections: sections[-1][1].append(line)

# The page is the app's home: the title on the leaves, then one column of reading, its headings in the swash letters.
places = ''.join(f'<section><h2 class="text-[1.75rem] leading-tight">{draw("h", where)}</h2><p class="mt-3 text-xl leading-[2]">{draw("t", what)}</p></section>'
                 for where, what in stops)
body = ''.join(f'<section><h2 class="text-[1.5rem] leading-normal">{draw("h", title)}</h2>'
               f'<div class="mt-2 space-y-3 text-[1.1875rem] leading-[2.1]">{"".join(f"<p>{draw(chr(116), p)}</p>" for p in paragraphs)}</div></section>'
               for title, paragraphs in sections)
h1, date, brand = draw('h', 'الخصوصية'), draw('s', updated), draw('h', 'بيّنة')

(root / 'index.html').write_text(f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self'">
<meta name="referrer" content="no-referrer">
<title>الخصوصية في بيّنة</title>
<meta name="description" content="ما يبقى على جهازك وما يخرج منه في تطبيق بيّنة">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="assets/icon.svg">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
<header class="bg-head text-cream">
<div class="mx-auto max-w-xl px-6 pt-8 pb-2">
<div class="flex items-center gap-3"><img src="assets/icon.svg" alt="" width="44" height="44" class="size-11 rounded-xl"><p class="text-2xl leading-none">{brand}</p></div>
<h1 class="mt-16 text-[4.5rem] leading-none md:text-[7rem]">{h1}</h1>
<p class="mt-4 text-base">{date}</p>
</div>
</header>
<div aria-hidden="true" class="leaves"></div>
<main class="mx-auto max-w-xl px-6 pb-24">
<div class="mt-6 space-y-12">{places}</div>
<div class="mt-24 space-y-14">{body}</div>
</main>
</body>
</html>
''')
