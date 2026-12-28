#!/usr/bin/env python3
"""Writes names/known.bx and names/entities.bx.

    python3 tools/names.py entities.json

Every name that the rules of HTML speak of gets a number, and the tables say
what each one is. `entities.json` is the standard's list of named characters,
from https://html.spec.whatwg.org/entities.json (or Python's own list, which
is the same, when it isn't given).
"""

import json
import re
import sys
from html.entities import html5
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- the elements

SPECIAL = """address applet area article aside base basefont bgsound blockquote body br button
caption center col colgroup dd details dir div dl dt embed fieldset figcaption figure footer form
frame frameset h1 h2 h3 h4 h5 h6 head header hgroup hr html iframe img input keygen li link listing
main marquee menu meta nav noembed noframes noscript object ol p param plaintext pre script search
section select source style summary table tbody td template textarea tfoot th thead title tr track
ul wbr xmp""".split()
SCOPE = "applet caption html table td th marquee object select template".split()
FORMATTING = "a b big code em font i nobr s small strike strong tt u".split()
IMPLIED = "dd dt li optgroup option p rb rp rt rtc".split()
THOROUGH = IMPLIED + "caption colgroup tbody td tfoot th thead tr".split()
VOID = """area base br col embed hr img input link meta source track wbr basefont bgsound frame
keygen param""".split()
RAW = "style script xmp iframe noembed noframes plaintext".split()
BREAKOUT = """b big blockquote body br center code dd div dl dt em embed h1 h2 h3 h4 h5 h6 head hr i
img li listing menu meta nobr ol p pre ruby s small span strong strike sub sup table tt u ul
var""".split()
HEADING = "h1 h2 h3 h4 h5 h6".split()
FOSTER = "table tbody tfoot thead tr".split()
END_OK = """dd dt li optgroup option p rb rp rt rtc tbody td tfoot th thead tr body html""".split()
LINES = """address article aside base blockquote body caption center col colgroup dd details dialog
dir div dl dt fieldset figcaption figure footer form frame frameset h1 h2 h3 h4 h5 h6 head header
hgroup hr html legend li link listing main menu meta nav noframes ol optgroup option p pre script
search section style summary table tbody td template tfoot th thead title tr ul""".split()

OTHER = """abbr acronym audio bdi bdo canvas cite data datalist del dfn dialog fencedframe image ins
kbd label legend map mark meter optgroup option output picture portal progress q rb rp rt rtc ruby
samp slot span sub sup time var video selectedcontent""".split()

FOREIGN = """svg math mi mo mn ms mtext annotation-xml mglyph malignmark desc foreignObject path
circle rect g use defs line polygon polyline ellipse stop symbol mrow mfrac msup msub semantics
annotation""".split()

ATTRIBUTES = """id class href src type value name content rel color face size encoding charset
http-equiv alt width height lang dir action method placeholder disabled checked selected for role
target onclick style title media sizes srcset loading tabindex aria-label aria-hidden data-id
property integrity crossorigin async defer colspan rowspan align maxlength required readonly
autocomplete viewbox fill stroke stroke-width d x y cx cy r points transform xmlns itemprop itemtype
itemscope datetime open hidden multiple hreflang char charoff scope headers start usemap ismap shape
coords low high optimum min max step pattern autofocus controls autoplay loop muted poster preload
kind srclang default reversed nowrap valign bgcolor border cellpadding cellspacing background
longdesc ping download referrerpolicy sandbox allow allowfullscreen decoding fetchpriority rev axis
compact noshade hspace vspace inputmode enterkeyhint minlength accept accept-charset enctype
novalidate formaction formmethod formtarget formenctype list srcdoc spellcheck translate
contenteditable draggable popover inert itemid itemref nonce is dirname cols rows wrap codebase
classid archive lowsrc dynsrc manifest profile icon playsinline aria-labelledby aria-describedby
aria-current aria-expanded aria-controls aria-owns aria-live accesskey clear rules frame rowgroup
imagesrcset imagesizes""".split()

NAMESPACED = {
    "xlink:actuate": 1, "xlink:arcrole": 1, "xlink:href": 1, "xlink:role": 1, "xlink:show": 1,
    "xlink:title": 1, "xlink:type": 1, "xml:lang": 2, "xml:space": 2, "xmlns": 3, "xmlns:xlink": 3,
}

SVG_TAGS = """altGlyph altGlyphDef altGlyphItem animateColor animateMotion animateTransform clipPath
feBlend feColorMatrix feComponentTransfer feComposite feConvolveMatrix feDiffuseLighting
feDisplacementMap feDistantLight feDropShadow feFlood feFuncA feFuncB feFuncG feFuncR feGaussianBlur
feImage feMerge feMergeNode feMorphology feOffset fePointLight feSpecularLighting feSpotLight feTile
feTurbulence foreignObject glyphRef linearGradient radialGradient textPath""".split()

SVG_ATTRIBUTES = """attributeName attributeType baseFrequency baseProfile calcMode clipPathUnits
diffuseConstant edgeMode filterUnits glyphRef gradientTransform gradientUnits kernelMatrix
kernelUnitLength keyPoints keySplines keyTimes lengthAdjust limitingConeAngle markerHeight
markerUnits markerWidth maskContentUnits maskUnits numOctaves pathLength patternContentUnits
patternTransform patternUnits pointsAtX pointsAtY pointsAtZ preserveAlpha preserveAspectRatio
primitiveUnits refX refY repeatCount repeatDur requiredExtensions requiredFeatures specularConstant
specularExponent spreadMethod startOffset stdDeviation stitchTiles surfaceScale systemLanguage
tableValues targetX targetY textLength viewBox viewTarget xChannelSelector yChannelSelector
zoomAndPan""".split()

# ---------------------------------------------------------------- what a tag does inside <body>

START_RULES = {
    "OTHER": [],
    "HTML": ["html"],
    "FOR_HEAD": "base basefont bgsound link meta noframes script style template title".split(),
    "BODY": ["body"],
    "FRAMES": ["frameset"],
    "BLOCK": """address article aside blockquote center details dialog dir div dl fieldset figcaption
        figure footer header hgroup main menu nav ol p search section summary ul""".split(),
    "TITLES": HEADING,
    "PRE": ["pre", "listing"],
    "FORM": ["form"],
    "LI": ["li"],
    "DD": ["dd", "dt"],
    "PLAIN": ["plaintext"],
    "BUTTON": ["button"],
    "LINK": ["a"],
    "FORMAT": "b big code em font i s small strike strong tt u".split(),
    "NOBR": ["nobr"],
    "OBJECT": ["applet", "marquee", "object"],
    "TABLE": ["table"],
    "ALONE": "area br embed img keygen wbr".split(),
    "INPUT": ["input"],
    "PARAM": ["param", "source", "track"],
    "RULER": ["hr"],
    "IMAGE": ["image"],
    "TEXTAREA": ["textarea"],
    "XMP": ["xmp"],
    "IFRAME": ["iframe"],
    "NOEMBED": ["noembed"],
    "NOSCRIPT": ["noscript"],
    "SELECT": ["select"],
    "OPTION": ["option"],
    "OPTGROUP": ["optgroup"],
    "RB": ["rb", "rtc"],
    "RP": ["rp", "rt"],
    "MATH": ["math"],
    "SVG": ["svg"],
    "OUTSIDE": "caption col colgroup frame head tbody td tfoot th thead tr".split(),
}

END_RULES = {
    "END_OTHER": [],
    "END_BODY": ["body"],
    "END_HTML": ["html"],
    "END_BLOCK": """address article aside blockquote button center details dialog dir div dl fieldset
        figcaption figure footer header hgroup listing main menu nav ol pre search section select
        summary ul""".split(),
    "END_FORM": ["form"],
    "END_P": ["p"],
    "END_LI": ["li"],
    "END_DD": ["dd", "dt"],
    "END_TITLES": HEADING,
    "END_FORMAT": FORMATTING,
    "END_OBJECT": ["applet", "marquee", "object"],
    "END_BR": ["br"],
    "END_TEMPLATE": ["template"],
}

FLAGS = [
    ("SPECIAL", SPECIAL, "closes no more than itself"),
    ("SCOPE", SCOPE, "what's open outside it isn't in scope inside"),
    ("FORMATTING", FORMATTING, "reopened after a block closes it"),
    ("IMPLIED", IMPLIED, "its end tag can be left out"),
    ("THOROUGH", THOROUGH, "the same, when a template ends"),
    ("VOID", VOID, "written without an end tag"),
    ("RAW", RAW, "its text is written as it is"),
    ("BREAKOUT", BREAKOUT, "ends SVG and MathML"),
    ("HEADING", HEADING, "h1 to h6"),
    ("FOSTER", FOSTER, "what doesn't belong in it goes before the table"),
    ("END_OK", END_OK, "may still be open at the end of the page"),
    ("LISTS", ["ol", "ul"], "ends the scope of an li"),
    ("TABLE_SCOPE", ["html", "table", "template"], "ends the scope of a table's parts"),
    ("LINES", LINES, "on lines of its own in readable HTML"),
]


def fnv(name: bytes) -> int:
    h = 0x811C9DC5
    for b in name:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h


def rows(numbers, width=96):
    lines, line = [], " "
    for n in numbers:
        piece = f" {n},"
        if len(line) + len(piece) > width:
            lines.append(line)
            line = " "
        line += piece
    lines.append(line.rstrip(","))
    return "\n".join(lines)


def text(names, width=100):
    """The names with a space or a new line after each, and where each starts.
    The first is the name of number 0: none."""
    lines, starts, at = [""], [0], 0
    for n in names[1:]:
        if lines[-1] and len(lines[-1]) + 1 + len(n) > width:
            lines.append("")
        elif lines[-1]:
            lines[-1] += " "
        starts.append(at)
        lines[-1] += n
        at += len(n) + 1
    starts.append(at)
    return '"""\n  ' + "\n  ".join(lines) + '\n  """', starts


def constant(name):
    return name.upper().replace("-", "_").replace(":", "_")


def slots(names, size):
    table = [0] * size
    for number, name in names:
        i = fnv(name.encode()) & (size - 1)
        while table[i]:
            i = (i + 1) & (size - 1)
        table[i] = number
    return table


def known():
    names = []
    for group in (SPECIAL, FORMATTING, IMPLIED, THOROUGH, VOID, RAW, BREAKOUT, LINES, OTHER, FOREIGN,
                  ATTRIBUTES, list(NAMESPACED), [n.lower() for n in SVG_TAGS + SVG_ATTRIBUTES],
                  ["definitionurl"], SVG_TAGS, SVG_ATTRIBUTES, ["definitionURL"]):
        for n in group:
            if n not in names:
                names.append(n)
    names.insert(0, "")
    number = {n: i for i, n in enumerate(names)}
    size = len(names)
    assert size < 1024

    flags = [0] * size
    for bit, (_, group, _) in enumerate(FLAGS):
        for n in group:
            flags[number[n]] |= 1 << bit
    start, end = [0] * size, [0] * size
    for table, rules in ((start, START_RULES), (end, END_RULES)):
        for i, group in enumerate(rules.values()):
            for n in group:
                assert table[number[n]] == 0, n
                table[number[n]] = i
    svg_tag = [i for i in range(size)]
    for n in SVG_TAGS:
        svg_tag[number[n.lower()]] = number[n]
    svg_attr = [i for i in range(size)]
    for n in SVG_ATTRIBUTES:
        svg_attr[number[n.lower()]] = number[n]
    space = [0] * size
    for n, s in NAMESPACED.items():
        space[number[n]] = s

    joined, starts = text(names)

    used = SPECIAL + FORMATTING + IMPLIED + OTHER + FOREIGN + ["type", "color", "face", "size", "encoding",
        "id", "class", "href", "src", "rel", "style", "lang", "name", "value", "checked", "disabled",
        "selected", "charset", "content", "http-equiv", "definitionurl", "definitionURL", "target",
        "xml:lang", "srcset"]
    used = list(dict.fromkeys(used))

    # Only the constants that the package speaks of.
    source = "\n".join(p.read_text() for p in HERE.rglob("*.bx") if p.name != "known.bx")
    spoken = set(re.findall(r"known\.([A-Z][A-Z0-9_]*)", source))

    out = [f"""/*
  names/known.bx: the names that HTML's rules speak of, each with a number, and
  what the rules say of each. Written by tools/names.py: change that, not this.

  A name that isn't here gets a number too, from {size} up, when a page has it.
*/

// How many names are known: the numbers below this one.
let KNOWN = {size}

// ================================================================ numbers
"""]
    seen = set()
    for n in used:
        c = constant(n)
        if c in seen:
            c = c + "_CAMEL"
        seen.add(c)
        if c in spoken:
            out.append(f"let {c} = {number[n]}")
    out.append("\n// ================================================================ what each one is, as bits\n")
    for bit, (name, _, why) in enumerate(FLAGS):
        if f"IS_{name}" in spoken:
            out.append(f"// {why[0].upper() + why[1:]}.\nlet IS_{name} = {1 << bit}")
    out.append(f"\nlet FLAGS = [\n{rows(flags)}\n]")
    out.append("\n// ================================================================ what its start tag does inside <body>\n")
    for i, name in enumerate(START_RULES):
        if f"ON_{name}" in spoken:
            out.append(f"let ON_{name} = {i}")
    out.append(f"\nlet ON_START = [\n{rows(start)}\n]")
    out.append("\n// ================================================================ and its end tag\n")
    for i, name in enumerate(END_RULES):
        if f"ON_{name}" in spoken:
            out.append(f"let ON_{name} = {i}")
    out.append(f"\nlet ON_END = [\n{rows(end)}\n]")
    out.append("\n// ================================================================ capitals and namespaces in SVG and MathML\n")
    out.append("// `foreignobject` is foreignObject inside <svg>.")
    out.append(f"let SVG_TAGS = [\n{rows(svg_tag)}\n]")
    out.append("\n// `viewbox` is viewBox.")
    out.append(f"let SVG_ATTRIBUTES = [\n{rows(svg_attr)}\n]")
    out.append("\n// 1 for xlink's, 2 for xml's, 3 for xmlns's.")
    out.append(f"let SPACES = [\n{rows(space)}\n]")
    out.append("\n// ================================================================ the names\n")
    out.append("// All of them, one after the other; where each one starts; and where to look\n// for the one with a given hash.")
    out.append(f"let NAMES = {joined}")
    out.append(f"\nlet STARTS = [\n{rows(starts)}\n]")
    lookup = slots([(i, n) for i, n in enumerate(names) if n], 1024)
    out.append(f"\nlet SLOTS = [\n{rows(lookup)}\n]")
    (HERE / "names" / "known.bx").write_text("\n".join(out) + "\n")
    print(size, "names")


def entities(path):
    if path:
        table = {k[1:]: v["characters"] for k, v in json.load(open(path)).items()}
        assert table == html5
    table = html5
    full = sorted(n[:-1] for n in table if n.endswith(";"))
    short = {n for n in table if not n.endswith(";")}
    assert all(n + ";" in table for n in short)
    joined, starts = text([""] + full)
    values = [0]
    for n in full:
        c = table[n + ";"]
        assert len(c) <= 2
        v = ord(c[0]) | (ord(c[1]) << 21 if len(c) == 2 else 0) | (1 << 42 if n in short else 0)
        values.append(v)
    lookup = slots(list(enumerate(full, 1)), 4096)
    longest = max(len(n) for n in full)
    out = f"""/*
  names/entities.bx: the {len(full)} named characters of HTML, `&eacute;` and the
  others. Written by tools/names.py: change that, not this.
*/

// The longest name, and the longest that works without its `;`.
let LONGEST = {longest}
let LONGEST_SHORT = {max(len(n) for n in short)}

// Set in the value of a name that works without its `;`, as `&copy`.
let SHORT = {1 << 42}

let NAMES = {joined}

let STARTS = [
{rows(starts)}
]

// The character, and a second one 21 bits higher when there are two.
let VALUES = [
{rows(values)}
]

let SLOTS = [
{rows(lookup)}
]
"""
    (HERE / "names" / "entities.bx").write_text(out)
    print(len(full), "named characters,", len(short), "of them without `;` too, longest", longest)


known()
entities(sys.argv[1] if len(sys.argv) > 1 else "")
