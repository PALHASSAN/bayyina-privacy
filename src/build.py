"""index.html from src/privacy.md (the text the app itself shows), word for word, lettered in Thmanyah.

Thmanyah's licence forbids hosting its font files, so no font is published: every word is drawn here as an SVG
outline, with the real text beside it for screen readers. Needs uharfbuzz, fonttools and the app's Fonts folder.
python3 src/build.py
"""
import html, re
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

root = Path(__file__).resolve().parents[1]
APP = Path('/Users/alhassan/iosApp/bayyina/bayyina')
FACES = {'d': 'thmanyahserifdisplay-Bold', 't': 'thmanyahseriftext-Regular', 's': 'thmanyahsans-Medium'}
fonts, defs = {}, {}
for key, name in FACES.items():
    path = APP / f'Fonts/{name}.otf'
    face = hb.Face(hb.Blob.from_file_path(str(path)))
    tt = TTFont(path)
    fonts[key] = (hb.Font(face), face.upem, tt.getGlyphSet(), tt.getGlyphOrder())


def glyph(key, gid):
    name = f'{key}{gid}'
    if name not in defs:
        _, _, glyphs, order = fonts[key]
        pen = SVGPathPen(glyphs)
        glyphs[order[gid]].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))   # font y goes up, SVG's down
        defs[name] = pen.getCommands()
    return name


def word(key, token):
    font, upem = fonts[key][:2]
    x, uses = 0, []
    # Latin and digits run the other way, so they are shaped apart; the pieces then sit right to left.
    for run in reversed([r for r in re.split(r'([A-Za-z](?:[A-Za-z.]*[A-Za-z])?|[٠-٩]+)', token) if r]):
        buf = hb.Buffer(); buf.add_str(run); buf.guess_segment_properties()
        if re.match(r'[A-Za-z٠-٩]', run): buf.direction = 'ltr'
        hb.shape(font, buf)
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            assert info.codepoint, (FACES[key], run)   # a missing letter must stop the build
            name = glyph(key, info.codepoint)
            if defs[name]: uses.append(f'<use href="#{name}" x="{x + pos.x_offset}" y="{-pos.y_offset}"/>')
            x += pos.x_advance
    return f'<svg viewBox="0 {-upem} {x} {upem * 1.5:.0f}" style="width:{x / upem:.3f}em">{"".join(uses)}</svg>'


def draw(key, text):
    return (f'<span class="sr-only">{html.escape(text)}</span><span aria-hidden="true" class="drawn">'
            + ' '.join(word(key, t) for t in text.split()) + '</span>')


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

# The three places, in the order they lie from the reader: a chain, as the app draws a sanad. The last is outside.
route = ''.join(
    f'<li class="relative ps-10 md:ps-0 md:pt-12"><span aria-hidden="true" class="stop {"stop-out" if i == len(stops) - 1 else ""}"></span>'
    f'<h2 class="text-[1.75rem] leading-none text-gold">{draw("d", where)}</h2><p class="mt-3 text-lg leading-[2]">{draw("t", what)}</p></li>'
    for i, (where, what) in enumerate(stops))
body = ''.join(
    f'<section class="grid gap-x-12 gap-y-3 border-t border-line py-10 first:border-t-0 md:grid-cols-[13rem_1fr]"><h2 class="text-2xl leading-normal text-accent">{draw("d", title)}</h2>'
    f'<div class="space-y-3 text-[1.1875rem] leading-[2.1]">{"".join(f"<p>{draw(chr(116), p)}</p>" for p in paragraphs)}</div></section>'
    for title, paragraphs in sections)
h1, date = draw('d', 'الخصوصية'), draw('s', updated)
brand = draw('d', 'بيّنة')
glyphs = ''.join(f'<path id="{k}" d="{d}"/>' for k, d in defs.items() if d)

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
<svg aria-hidden="true" width="0" height="0" class="absolute"><defs>{glyphs}</defs></svg>
<header class="bg-head text-cream">
<div class="mx-auto max-w-4xl px-6 pt-8 pb-14 md:pb-20">
<div class="flex items-center gap-3"><img src="assets/icon.svg" alt="" width="44" height="44" class="size-11 rounded-xl"><p class="text-2xl leading-none">{brand}</p></div>
<h1 class="mt-12 text-6xl leading-none md:text-8xl">{h1}</h1>
<p class="mt-4 text-base opacity-75">{date}</p>
<ol class="chain mt-12 grid gap-10 md:mt-16 md:grid-cols-3 md:gap-8">{route}</ol>
</div>
</header>
<main class="mx-auto max-w-4xl px-6 pt-4 pb-20">
{body}
</main>
</body>
</html>
''')
