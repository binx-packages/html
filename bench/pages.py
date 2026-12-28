"""
Writes the pages that the benchmark reads: python3 pages.py FOLDER

Made up here, the same at each run: a small page, an article (mostly words), a
shop (mostly tags and attributes), a table, and a page with every mistake.
"""

import os
import random
import sys

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
rng = random.Random(1642)

WORDS = (
    "neige hiver café marché rue pont fleuve quartier ruelle balcon escalier dépanneur bagel poutine "
    "érable montagne parc vélo métro trottoir librairie théâtre lumière matin soir voisin jardin "
    "the and of to in a is that for on with as at from by it was are this which city street winter river"
).split()
PLACES = "Rosemont Verdun Outremont Lachine Villeray Hochelaga Ahuntsic Griffintown Laval Longueuil Québec Gatineau".split()


def words(n):
    return " ".join(rng.choice(WORDS) for _ in range(n))


def sentence():
    s = words(rng.randint(6, 18))
    return s[0].upper() + s[1:] + rng.choice([".", ".", ".", "?", " &mdash; " + words(3) + ".", " &amp; " + words(2) + "."])


def rich():
    parts = []
    for _ in range(rng.randint(2, 6)):
        s = sentence()
        r = rng.random()
        if r < 0.25:
            s = f'<a href="/{rng.choice(PLACES).lower()}/{rng.randint(1, 9999)}?page=2&amp;sort=new">{s}</a>'
        elif r < 0.4:
            s = f"<strong>{s}</strong>"
        elif r < 0.5:
            s = f"<em>{s}</em>"
        parts.append(s)
    return " ".join(parts)


def head(title):
    return f"""<!DOCTYPE html>
<html lang="fr-CA">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="stylesheet" href="/css/app.css?v=12">
  <script>window.page = {{"id": {rng.randint(1, 9999)}, "tags": ["<b>", "a && b"]}};</script>
  <style>.card > a:hover {{ color: #c00 }} body::before {{ content: "<" }}</style>
</head>
<body class="page">
  <header class="top"><nav><ul>
""" + "".join(f'    <li class="item"><a class="link" href="/{p.lower()}">{p}</a></li>\n' for p in PLACES) + "  </ul></nav></header>\n"


FOOT = '  <footer><p>&copy; 2026 Marché du Nord</p></footer>\n</body>\n</html>\n'


def article(size):
    s = [head("Marcher dans la neige"), '<main><article>\n<h1>Marcher dans la neige</h1>\n']
    n = 0
    while sum(map(len, s[-1:])) and n < size:
        r = rng.random()
        if r < 0.08:
            p = f'<h2 id="s{n}">{words(5)}</h2>\n'
        elif r < 0.14:
            p = "<ul>\n" + "".join(f"  <li>{rich()}</li>\n" for _ in range(5)) + "</ul>\n"
        elif r < 0.18:
            p = f"<blockquote><p>{rich()}</p></blockquote>\n"
        elif r < 0.21:
            p = f'<pre><code class="language-bx">let a = {n} &lt; 3\nprint(a)\n</code></pre>\n'
        else:
            p = f"<p>{rich()}</p>\n"
        n += len(p)
        s.append(p)
    return "".join(s) + "</article></main>\n" + FOOT


def shop(size):
    s = [head("Boutique"), '<main class="grid" id="products">\n']
    n = 0
    k = 0
    while n < size:
        k += 1
        place = rng.choice(PLACES)
        p = f"""  <div class="card card-{k % 7} {'sale' if k % 5 == 0 else 'regular'}" id="p{k}" data-id="{k}" data-place="{place}">
    <a class="card-link" href="/p/{k}?ref=list&amp;pos={k}"><img class="card-image lazy" src="/img/{k}.webp" alt="{words(3)}" width="320" height="240" loading="lazy"></a>
    <div class="card-body">
      <h3 class="card-title"><a href="/p/{k}">{words(3)}</a></h3>
      <p class="card-text">{words(8)}</p>
      <span class="price" data-cents="{rng.randint(100, 99999)}">{rng.randint(1, 999)},{rng.randint(10, 99)}&nbsp;$</span>
      <button type="button" class="btn btn-primary" disabled aria-label="Ajouter">Ajouter</button>
    </div>
  </div>
"""
        n += len(p)
        s.append(p)
    return "".join(s) + "</main>\n" + FOOT


def table(size):
    s = [head("Registre"), "<table>\n<thead><tr><th>No<th>Quartier<th>Date<th>Total</tr></thead>\n<tbody>\n"]
    n = 0
    k = 0
    while n < size:
        k += 1
        p = f"<tr><td>{k}</td><td>{rng.choice(PLACES)}</td><td>2026-{rng.randint(1, 12):02}-{rng.randint(1, 28):02}</td><td class=n>{rng.randint(1, 99999)}</td></tr>\n"
        n += len(p)
        s.append(p)
    return "".join(s) + "</tbody></table>\n" + FOOT


def soup(size):
    bits = ["<p>", "<b>", "<i>", "</b>", "</p>", "</i>", "<div>", "</div>", "<table>", "<tr>", "<td>", "</table>", "<a href=x>",
            "</a>", "<li>", "<ul>", "</ul>", "<br/>", "<font color=red>", "</font>", "<!-- x -->", "&notit;", "&#x80;", "<select>",
            "<option>", "</select>", "<svg><g>", "</svg>", "text ", "< ", "</>", "<h1>", "</h2>", "<form>", "</form>"]
    s = []
    n = 0
    while n < size:
        p = "".join(rng.choice(bits) + (words(2) if rng.random() < 0.5 else "") for _ in range(20)) + "</table></div></p>" * 2 + "\n"
        n += len(p)
        s.append(p)
    return "".join(s)


for name, text in [
    ("small", article(8_000)),
    ("article", article(120_000)),
    ("shop", shop(400_000)),
    ("table", table(1_000_000)),
    ("mistakes", soup(100_000)),
]:
    with open(os.path.join(out, name + ".html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
