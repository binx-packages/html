# html

Reads, searches, changes, writes and cleans HTML, for [BinX](https://binx-lang.org). In PHP these are `Dom\HTMLDocument`, Symfony's `DomCrawler` and its `HtmlSanitizer`; in JavaScript, jQuery on a page.

```binx
import html

let page = html.parse("<title>Bagels</title><ul><li><a href=/sesame>Sesame</a><li><a href=/poppy>Poppy</a></ul>")

for link in page.find_all("ul a[href]") {
  print("{link.text()}: {link.attr("href") ?? ""}")        // Sesame: /sesame
}

// What a visitor wrote, safe to put in a page
print(html.clean("<b onclick=steal()>Hi</b><script>steal()</script>"))   // <b>Hi</b>
```

- **It reads as browsers do**, whatever is missing or wrong: the WHATWG standard, checked with its own tests.
- **Every CSS selector that a page at rest can answer**, and jQuery's ways of walking and changing.
- **Cleaning that is safe as it is**: a list of what may stay, and never a script.
- **Fast**: a page of 125 KB in 0.4 ms, more than twice as fast as Go and Rust. [Where it's slower](#speed) is said too.
- **No page is slow**, however it's made to be, and none stops the program.
- **No permission**: it reaches no file and no network.

## Installing

```sh
binx add github.com/binx-packages/html
```

It needs a BinX with private fields.

## Contents

- [Reading](#reading)
- [Searching](#searching)
- [Selectors](#selectors)
- [What a node says](#what-a-node-says)
- [Many at once: a selection](#many-at-once-a-selection)
- [Changing](#changing)
- [Writing](#writing)
- [Cleaning what strangers wrote](#cleaning-what-strangers-wrote)
- [A page that isn't UTF-8](#a-page-that-isnt-utf-8)
- [Letters and tags](#letters-and-tags)
- [Compared with Go, Rust and PHP](#compared-with-go-rust-and-php)
- [Speed](#speed)
- [How it works](#how-it-works)
- [Limits](#limits)
- [Tests](#tests)

## Reading

```binx
let page = html.parse("<p>one<p>two")
print(page.html())      // <html><head></head><body><p>one</p><p>two</p></body></html>

let piece = html.fragment("<li>one<li>two")
print(piece.html())     // <li>one</li><li>two</li>
```

Reading never fails: HTML has a rule for every mistake, and what comes out is what a browser makes of the same text.

| | |
|---|---|
| `html.parse(text)` | A whole page. `<html>`, `<head>` and `<body>` are there, written or not |
| `html.fragment(text)` | A piece of one, as it reads in a `<body>`, with nothing around it |
| `html.fragment_in(text, "tr", options)` | As it reads in another element: a `<td>` is lost outside a row. For a piece of a drawing, `"svg"` or `"svg g"` |
| `html.parse_with(text, options)` | With your settings |
| `html.parse_bytes(data, options)` | [Bytes, in whatever they're written](#a-page-that-isnt-utf-8) |

| `html.Options(...)` | Default | |
|---|---|---|
| `scripts` | `false` | Read as a browser that runs scripts: what's in `<noscript>` is text then |
| `max_depth` | `512` | How deep elements go into each other, as in browsers. What's deeper goes beside. The least is 8 |
| `max_reopened` | `100_000` | How often formatting that nobody closed, as in `<b><p><p><p>`, is opened again in all |
| `max_bytes` | `0` | What comes after so many bytes isn't read. `0`: as much as fits, 1 GiB |
| `charset` | `""` | What the server says that the bytes are written in, for `parse_bytes` |

A page has these, and all that a node has for searching:

| | |
|---|---|
| `page.title()` | Its `<title>`, or `""` |
| `page.root()`, `page.head()`, `page.body()` | `<html>`, `<head>` and `<body>`, or `none` |
| `page.whole()` | The page as a node, with everything in it |
| `page.text()`, `page.lines()`, `page.words()` | [What it says](#what-a-node-says) |
| `page.mode()` | How browsers draw it: `html.Standard`, or `html.Almost` and `html.Old` for old pages |

## Searching

```binx
let page = html.parse("<main><h1>Metro</h1><p class=late>Green line</p><p>Blue line</p></main>")

match page.find("p.late") {
  some(p) -> print(p.text())                      // Green line
  none -> print("All on time")
}
print(page.find_all("main p").len())              // 2
print(page.pick("p").without(".late").text())     // Blue line
```

| | |
|---|---|
| `find(css)` | The first element, or `none` |
| `find_all(css)` | All of them, as a list of nodes |
| `pick(css)` | All of them as [one thing](#many-at-once-a-selection), to filter and to change |

A page, a node and a selection have all three (a selection's `find` gives a selection). A node also has `matches(css)`, whether it fits, and `closest(css)`, the nearest one that fits: itself or what it's in.

**A selector is code.** In these calls it has to be the program's own text, as SQL has to be: a visitor's word in it stops the build, and a wrong selector stops the program where it's used. For words that come from outside there are three ways:

```binx
let typed = "O'Reilly & \"co\""
let page = html.parse("<a title=\"O'Reilly &amp; &quot;co&quot;\" id=1st>books</a>")

// A value, between quotes
print(page.pick("[title={html.quoted(typed)}]").len())      // 1

// A class or an id
print(page.pick("#{html.name("1st")}").len())               // 1

// The whole selector: it fails when it's wrong
let wanted = html.selector("a[title") catch e {
  print(e.message)
  return
}
print(wanted.find_all(page.whole()).len())
```

`html.selector` is also for a selector to use many times: reading it takes about as long as a search in a small page. It has `find`, `find_all`, `pick`, `matches` and `closest`, which take a node, `filter` and `without`, which take a selection, and `weights()`: how strong it is where styles compete (`ids`, `classes`, `names`).

## Selectors

| | |
|---|---|
| `p`, `*`, `.price`, `#top` | By name, class and id |
| `[href]`, `[a=b]`, `[a~=b]`, `[a\|=b]`, `[a^=b]`, `[a$=b]`, `[a*=b]`, `[a!=b]` | By attribute. ` i` before the `]`: capitals don't count. `!=` also takes those without it |
| `a b`, `a > b`, `a + b`, `a ~ b`, `a, b` | In, right in, right after, after, or |
| `:not(...)`, `:is(...)`, `:where(...)` | With any selectors in them |
| `:has(...)` | With one in it: `li:has(> img)`, `h2:has(+ p)`. `:has-child(...)` is `:has(> ...)` |
| `:first-child`, `:last-child`, `:only-child`, `:nth-child(2n+1)`, `:nth-last-child(...)` | By place, from 1 |
| `:first-of-type`, `:last-of-type`, `:only-of-type`, `:nth-of-type(...)`, `:nth-last-of-type(...)` | By place among those of the same name |
| `:contains("text")`, `:contains-own("text")` | With this text in it, or right in it and not in an element inside. ` i` before the `)`: capitals don't count |
| `:empty` | With nothing in it, not even a space |
| `:checked`, `:disabled`, `:enabled`, `:input` | In forms. `:input` is every `<input>`, `<select>`, `<textarea>` and `<button>` |
| `:link`, `:any-link` | A link with an address |
| `:lang(fr)` | In this language, as `lang` says around it |
| `:root`, `:scope` | `<html>`, and what the search is in: `:scope > li` |
| `:hover`, `:focus`, `:visited` and the like | Read, and never fit: nobody is looking at the page |

## What a node says

```binx
let page = html.parse("<div class='card big' data-price=4.50><h2>Poutine</h2><p>Fries,  curds<br>and gravy</div>")
let card = page.find(".card") ?? page.whole()

print(card.attr("data-price") ?? "?")     // 4.50
print(card.has_class("big"))              // true
print(card.text())                        // PoutineFries,  curdsand gravy
print(card.words())                       // Poutine Fries, curds and gravy
print(card.children().len())              // 2
```

| | |
|---|---|
| `attr(name)`, `has_attr(name)`, `attrs()` | The value or `none`; whether it's there; all of them, each with `name` and `value` |
| `id_attr()`, `classes()`, `has_class(name)` | `""` without an id |
| `text()` | All the text in it, letter for letter |
| `own_text()`, `texts()` | Only what isn't in an element inside; each piece of text apart |
| `lines()`, `words()` | As a reader sees it: a line for each paragraph, item and `<br>`, spaces made one, no scripts. `words()` is all in one line |
| `name()`, `kind()`, `is_element()` | `"h2"`; `html.Element`, `Text`, `Comment`, `Doctype`, `Instruction` or `Whole` |
| `space()` | `html.Html`, `Svg` or `MathMl`: what the element belongs to |
| `line()` | The line of the text where it starts, or `none` |
| `html()`, `outer_html()`, `readable()` | [As HTML](#writing) |
| `parent()`, `next()`, `prev()` | The node it's in; the next and the previous element. Or `none` |
| `parents()`, `children()` | The elements around it, nearest first; those right in it |
| `contents()`, `descendants()` | With texts and comments: right in it; all in it |
| `contains(other)` | Whether the other node is in it |

## Many at once: a selection

`pick` gives a selection: some nodes of a page, each once. All its steps give another, so they follow each other as in jQuery.

```binx
let page = html.parse("<ul><li>a<li class=x>b<li>c<li>d</ul>")
print(page.pick(".x").next_all().and(page.pick(".x")).in_order().texts().join(" "))    // b c d
```

| | |
|---|---|
| `len()`, `is_empty()`, `nodes()`, `at(i)`, `first()`, `last()` | `at` with a number below 0 counts from the end. `none` when there's none |
| `filter(css)`, `without(css)`, `having(css)` | Those that fit, that don't, and that have one that fits in them |
| `filter_with(fn(node) => ...)` | Those that a function says yes to |
| `slice(from, to)`, `and_in(other)`, `except(other)` | Some by place; those that are in the other too; those that aren't |
| `and(other)`, `in_order()` | Both together; as the page has them |
| `find(css)`, `closest(css)` | In them; the nearest around each |
| `children()`, `contents()`, `parent()`, `parents()`, `parents_until(css)` | Of all of them |
| `next()`, `next_all()`, `next_until(css)`, `prev()`, `prev_all()`, `prev_until(css)`, `siblings()` | |
| `text()`, `texts()` | All together, and one for each |
| `attr(name)`, `attrs(name)` | The first one's, and a list of all |
| `matches(css)`, `has_class(name)`, `contains(node)`, `index_of(node)` | Whether one does; the place, or `none` |
| `html()`, `outer_html()` | What's in the first; all of them, with their tags |

## Changing

A page changes with its own functions. Each takes a node, a selection or a list of nodes. As values in BinX are copied, `var copy = page` is another page, and nodes keep what they were found with: after a change, look for them again to see what is new.

```binx
var page = html.fragment("<ul><li>bread</li></ul>")

page.append(page.pick("ul"), "<li class=new></li>")
page.set_text(page.pick(".new"), "salt & <pepper>")           // a text can't become a tag
page.set_attr(page.pick("li"), "data-shop", "Jean-Talon")
page.remove_class(page.pick(".new"), "new")
page.wrap(page.pick("ul"), "<section><div></div></section>")

print(page.html())
// <section><div><ul><li data-shop="Jean-Talon">bread</li><li data-shop="Jean-Talon">salt &amp; &lt;pepper&gt;</li></ul></div></section>
```

| | |
|---|---|
| `set_attr(some, name, value)`, `remove_attr(some, name)` | |
| `add_class(some, "big red")`, `remove_class`, `toggle_class` | |
| `set_text(some, text)`, `set_html(some, html)`, `empty(some)` | What's in them |
| `append(some, html)`, `prepend(some, html)` | In them, last or first |
| `before(some, html)`, `after(some, html)`, `replace(some, html)` | Beside them, or instead |
| `insert(some, place, html)` | The same, with the place as a value: `html.Before`, `First`, `Last`, `After`, `Instead` |
| `remove(some)`, `unwrap(some)` | With all that's in them; only their tags |
| `rename(some, "strong")` | Another name, and all the rest as it was |
| `wrap(some, html)`, `wrap_all(some, html)`, `wrap_inner(some, html)` | Each in a copy of the HTML; all in one; what's in each |
| `move(some, place, to)` | To another place in the page |
| `copy(some, place, to)` | Copies, of nodes of this page or another |

**The HTML has to be the program's own**: a visitor's text there stops the build, unless it went through `html.clean`, `html.escape` or `http.escape`. For a text alone, `set_text` and `set_attr` take anything.

HTML is read as the place where it goes needs it: `<td>` in a row is a cell. An address in `set_attr` isn't checked: a visitor's own could be `javascript:...`. Put it in with `html.clean`, or look at how it starts.

Nodes of another page, or of a copy that changed since, stop the program with a message, instead of changing something else.

## Writing

| | |
|---|---|
| `page.html()` | The page, as the standard says to write it |
| `node.html()`, `node.outer_html()` | What's in it, and with its own tag |
| `page.readable()`, `node.readable()` | For a person: a line for each block, two spaces for each level. What a reader sees stays the same |

All count as the program's own HTML, for `http.html(page.html())`: so a page that came from outside does too. **Clean it first if you didn't write it.**

## Cleaning what strangers wrote

`html.clean` is for a comment, a review or a text from an editor in the browser. It keeps what people write with (words, lists, tables, links, images) and leaves out all the rest:

```binx
let review = "<h2>Très bon</h2> <a href=\"javascript:steal()\">menu</a> <a href=\"https://example.com\">photo</a>
<img src=x onerror=steal()><style>body \{ display: none }</style><blink>!</blink>"

print(html.clean(review))
// <h2>Très bon</h2> <a>menu</a> <a href="https://example.com" rel="noopener noreferrer nofollow">photo</a>
// <img src="x">!

print(html.strip("<p>Fries &amp; <b>gravy</b>"))    // the text alone, as HTML: Fries &amp; gravy
```

It isn't a list of bad things to look for: the text is read as a browser reads it, a new page is made with only what the rules name, and that is written. What it gives counts as the program's own HTML, so it can go to `http.html`, `page.append` and the like.

### Your own rules

Make a cleaner once, and use it for every text:

```binx
let rules = html.Rules(
  id_prefix: "comment-",
  classes: {"code": ["language-php", "language-binx"]},
  rel: [html.Nofollow, html.Ugc],
  away_in_new_tab: true,
)
let comments = html.cleaner(rules.allow("p", ["id"]).refuse(["img", "h1", "h2"]))

print(comments.clean("<h1>Hello</h1><p id=top class=x>See <code class=language-php>echo</code>"))
// Hello<p id="comment-top">See <code class="language-php">echo</code></p>
```

| `html.Rules(...)` | Default | |
|---|---|---|
| `elements` | What people write with ([the list](cleaning/lists.bx)) | Those that stay, each with the attributes that only it may have |
| `attributes` | `dir`, `lang`, `title` | What any of them may have |
| `attributes_from`, `elements_from` | none | Starts of names that may stay: `["data-"]`, `["my-"]` |
| `dropped` | `script`, `style`, `title`, `template`, `noscript`, `noembed`, `noframes`, `iframe`, `object` | They go with all that's in them. Of the others that go, what's in them stays |
| `values` | none | Attributes that may only say one of these: `{"input type": ["checkbox"]}` |
| `given` | none | Attributes that you give, whatever the text says: `{"img loading": "lazy"}` |
| `classes` | none | The classes that an element may have; `"*"` for any element |
| `styles` | none | The CSS properties that `style` may set: `["color", "text-align"]`. Never one that loads something |
| `schemes` | `http`, `https`, `mailto`, `tel`, `sms`, `ftp`, `ftps`, `sftp`, `xmpp`, `irc`, `ircs`, `geo` | How an address may start |
| `image_schemes` | `http`, `https` | The same for images |
| `data_images` | `false` | Images that are in the address itself: PNG, GIF, JPEG, WebP, AVIF. Never SVG |
| `relative` | `true` | Addresses without a scheme, `/orders/12` |
| `base` | `""` | What they're relative to: they come out whole |
| `rel` | `Noopener`, `Noreferrer`, `Nofollow` | What each link says. Also `Ugc`, `Sponsored`, `External` |
| `away_rel` | as `rel` | The same for links to another site |
| `away_in_new_tab` | `false` | Those links open in another tab |
| `iframes` | none | The sites that an `<iframe>` may show: `["www.youtube-nocookie.com"]` |
| `sandbox` | `Scripts`, `SameOrigin`, `Presentation` | What such a page may do there. All of them are cases of `html.Sandbox` |
| `comments` | `false` | `<!-- -->` stays |
| `id_prefix` | `""` | In front of every id and name, so that none can be taken for one of yours |
| `spaces` | `false` | A space where the tag of a block was: `<p>one</p><p>two</p>` isn't `onetwo` |
| `change` | none | A function asked about each attribute that stays: `fn(element, name, value) => ...`, with the value to write or `none`. Its answer is looked at by the other rules |
| `max_depth` | `512` | How deep elements go into each other |

| | |
|---|---|
| `rules.allow(element, attributes)`, `rules.refuse(elements)`, `rules.refuse_attributes(element, attributes)` | The same rules with one thing changed |
| `html.no_tags()` | Rules without any tag, as `html.strip` has |
| `html.cleaner(rules)` | Ready to use. Rules that can't be safe stop the program here, and say why |
| `html.checked_cleaner(rules)` | The same for rules from a file: they fail with `Invalid` |
| `cleaner.clean(text)`, `cleaner.page(text)` | As HTML, or as a page to search and change |

Whatever the rules say, there is no way to allow `<script>`, `<style>`, `<svg>`, `<math>`, `<template>` or another element whose inside isn't read as other HTML is, nor `on...`, `srcdoc`, `javascript:` or `data:` for a page. Bluemonday has a switch for some of these; it's left out here because that is how scripts get past a cleaner.

### What it doesn't promise

- **Where you put it counts.** It's safe between tags: `<div>{html.clean(text)}</div>`. In an attribute, in a `<script>`, `<style>`, `<textarea>` or `<title>`, it isn't: use `html.escape` for an attribute, and nothing of a stranger's in the others.
- **It must be the last step.** Changing the text afterwards (cutting it, replacing words, turning Markdown into HTML) can undo it.
- **What it looks like**: a stranger's `<h1>` or huge table is still one. A tag that closes one of yours can't come out, but HTML closes some by itself: a `<div>` ends the `<p>` it's in. Put the result in a `<div>`.
- **Images tell**: `<img src="https://...">` lets that site see who reads the page. `refuse(["img"])`, or a Content-Security-Policy.
- **What it says**: spam, lies and links to bad pages stay. So do words that pretend to be yours.
- **Ids and classes** are only as good as your rules: with ids allowed and no `id_prefix`, a stranger's can be taken for one of yours by your scripts.
- **A page that a script of yours reads again**, as a template of Vue, Alpine or Angular: `{{ ... }}` is only text here.
- **Old browsers**: it follows today's standard. Internet Explorer read HTML in its own ways.

A Content-Security-Policy beside it is a second lock, and worth having.

## A page that isn't UTF-8

A `String` is always UTF-8, so a page in something else comes as `Bytes`:

```binx
let data = "<meta charset=iso-8859-1><p>caf".to_bytes()
print(html.encoding_of(data, "") catch html.Utf8)        // windows-1252

let page = html.parse_bytes(data, html.Options(charset: "windows-1252"))
print(page.text())                                       // caf
```

What it's written in is what the first bytes say (a mark that some editors put there), or else `charset`, from the header `Content-Type`, or else its own `<meta>`. When nothing says it, it's UTF-8, or Windows-1252 when it can't be UTF-8.

It reads UTF-8, UTF-16 and Windows-1252 (Latin-1 and ASCII too). Bytes that mean nothing become `�`. For another encoding it fails with `Invalid`, and names it: the package [text](https://github.com/binx-packages/text) turns those into a `String`, and then `html.parse` reads it.

## Letters and tags

| | |
|---|---|
| `html.escape(text)` | A text as HTML that shows it: the same as `http.escape` |
| `html.escape_unquoted(text)` | For an attribute without quotes around it |
| `html.unescape(text)` | The other way: `&eacute;` is `é`. What comes out isn't HTML |
| `html.has_tags(text)` | Whether there's a tag or a comment in it, or only words: `a < b` is words |
| `html.tokens(text)` | The tags and texts as they're written, with no tree: each has `kind`, `ends`, `name`, `text`, `attrs`, `closes_itself` |

```binx
for t in html.tokens("<p class=x>caf&eacute;</p>") {
  print("{t.kind} {t.ends} {t.name}{t.text}")
}
// element false p
// text false café
// element true p
```

## Compared with Go, Rust and PHP

Go is goquery 1.14 with cascadia 1.3.5 and golang.org/x/net/html 0.65, and bluemonday 1.0.27. Rust is scraper 0.29 with html5ever and selectors, and ammonia 4.2.7. PHP is `Dom\HTMLDocument` of PHP 8.5, and Symfony's HtmlSanitizer.

| | html | Go | Rust | PHP |
|---|---|---|---|---|
| Reads by the standard, mistakes included | yes | yes | yes | yes |
| `<?target data?>`, new in the standard | yes | no: a comment | no: a comment | no: a comment |
| A piece as it reads inside an element | yes | yes | with html5ever, not scraper | yes |
| Selectors: names, classes, attributes, places, `:not` | yes | yes | yes | yes |
| `:has(...)` | yes | yes | yes | yes |
| `:is(...)`, `:where(...)` | yes | no | yes | yes |
| `:contains("text")` | yes | yes | no | no |
| `:checked`, `:disabled`, `:link` | yes | yes | no | yes |
| `:lang`, `:scope` | yes | only `:lang` | only `:scope` | no |
| By regular expression | no | yes | no | no |
| A wrong selector from outside fails | yes, and says where | yes | most: `a[t` passes | yes |
| Walking: parents, siblings, closest, until | yes | yes | in part: the tree's own steps | `closest`, and the tree's own steps |
| Changing: append, wrap, replace, classes | yes | yes | only by hand on the tree | yes, wrapping by hand |
| The text as a reader sees it, in lines | yes | no | no | no |
| Written for a person to read | yes | no | no | no |
| Pages that aren't UTF-8 | UTF-16, Windows-1252; the others with `text` | yes, with x/net/html/charset | with encoding_rs | yes |
| The line of an element | yes | no | no | no |
| Tags without a tree | yes | yes | yes, html5ever | no |
| Cleaning, safe as it is | yes | bluemonday | ammonia | HtmlSanitizer |
| Classes, styles, sites of an `<iframe>`, ids with a prefix | yes | all but the prefix | all but the sites | only the sites, for all that loads |
| Rules that aren't safe are refused | yes | no | in part | no |
| A stranger's text in HTML or a selector stops the build | yes | no | no | no |

If you come from there:

| There | Here |
|---|---|
| `goquery.NewDocumentFromReader(r)` | `html.parse(text)` |
| `doc.Find("a").Each(func(i, s) ...)` | `for a in page.find_all("a") { ... }` |
| `s.Text()`, `s.Attr("href")`, `s.Html()` | `s.text()`, `s.attr("href")`, `s.html()` |
| `s.Not(".x")`, `s.Has("b")`, `s.Eq(1)`, `s.End()` | `s.without(".x")`, `s.having("b")`, `s.at(1)`; keep the one before in a name |
| `s.AppendHtml(...)`, `s.SetText(...)`, `s.Remove()` | `page.append(s, ...)`, `page.set_text(s, ...)`, `page.remove(s)` |
| `Selector::parse("a")?`, `doc.select(&sel)` | `html.selector("a")`, `sel.find_all(page.whole())`; or `page.find_all("a")` |
| `ammonia::clean(text)`, `bluemonday.UGCPolicy().Sanitize(text)` | `html.clean(text)` |
| `bluemonday.StrictPolicy()`, `strip_tags($text)` | `html.strip(text)` |
| `$crawler->filter('a')->each(...)`, `$dom->querySelectorAll('a')` | `page.find_all("a")` |
| `$crawler->filter('h1')->text()` | `page.pick("h1").text()` |

## Speed

Pages made for this by `bench/pages.py`: an article with links and notes, a shop with 647 products, a table of 1 MB, and a page full of mistakes. On an Apple M1 with macOS, in microseconds; "tuned" is `binx build --unchecked`. Three runs of each, taking turns, the best kept: `bench/run.sh`. Other programs were running, on 8 cores (a load of 64 at the start and 52 at the end), so expect a tenth more or less.

| (µs) | html | html (tuned) | Go | Rust |
|---|---|---|---|---|
| read: small, 10 KB | 39 | 33 | 82 | 99 |
| read: an article, 125 KB | 427 | 366 | 874 | 960 |
| read: a shop, 403 KB | 1,554 | 1,308 | 5,987 | 7,320 |
| read: a table, 1 MB | 8,458 | 7,443 | 22,720 | 24,880 |
| read: mistakes, 102 KB | 1,227 | 1,104 | 4,060 | 3,549 |
| write: article | 269 | 225 | 179 | 153 |
| write: shop | 1,062 | 989 | 975 | 640 |
| write: table | 3,940 | 3,649 | 3,604 | 2,717 |
| find `.card` | 157 | 101 | 195 | 77 |
| find `main .card > .card-body a[href]` | 303 | 220 | 378 | 127 |
| find `div:nth-child(2n+1):not(:last-child)` | 169 | 134 | 1,329 | 118 |
| find `.card:has(button)` | 411 | 333 | 277 | 152 |
| find `tr td:last-child` | 1,804 | 1,363 | 2,317 | 904 |
| title, price and link of each card | 1,052 | 904 | 901 | 440 |
| the first `h1` of a small page, read for it | 40 | 35 | 84 | 96 |
| a class and an attribute on each link, in a copy | 579 | 549 | 910 | - |
| clean: small | 72 | 65 | 134 | 140 |
| clean: article | 835 | 733 | 1,400 | 1,508 |
| clean: shop | 2,933 | 2,583 | 10,021 | 9,719 |
| clean: mistakes | 2,172 | 2,016 | 2,736 | 5,293 |

The searches are in the shop's page. Go is goquery, x/net/html and bluemonday with Go 1.25.4; Rust is scraper, html5ever and ammonia with Rust 1.100.1. All found and read the same number of things. A `-` is what scraper has no function for. Cleaning isn't quite the same work: each has rules of its own.

- **Reading** takes half of Go's time or less, and less than half of Rust's; a page with many short tags, a fourth.
- **Cleaning** is about twice as fast as ammonia or more, and 1.3 to 3.4 times as fast as bluemonday.
- **Writing is where it's slower**: an article takes half as long again as in Go, the other two a tenth more, and all 1.4 to 1.8 times as long as in Rust.
- **Searching** is faster than Go but for `:has`, which takes half as long again, and many small searches one after the other, a sixth more. Rust is faster in all of these, up to 2.7 times.

## How it works

- A page is a few lists of numbers and one text, the page's own: an element is eight numbers in a row, and a text is where it starts and ends in the source. Nothing is copied while reading, but for letters like `&eacute;`.
- The tags and the tree are read in one go. The rules of the standard are tables where they can be, and functions where they can't.
- A selector becomes a short program of numbers. It goes through the page once, whatever is in it, and keeps for each level what fitted above: nothing is tried twice. `:has` and places by name take a few times through instead of one.
- Cleaning reads the page, makes a new one with what the rules name, and writes that one.

## Limits

- **A page is in memory, whole**: 1 GiB at the most, and about 10 to 25 times its size: the more tags, the more. `max_bytes` stops sooner. There's no reading from a stream, a piece at a time, as html5ever and Go's tokenizer can.
- **No script runs.** A page that a script fills in the browser is empty here, and the copy that a browser keeps in `<selectedcontent>` isn't made.
- **No regular expressions in selectors** (`[a#=...]`, `:matches(...)` in cascadia): use `filter_with`. No `:nth-child(2 of .x)`, no namespaces (`svg|a`) and nothing like `::before`: goquery and scraper don't have these either.
- **`:contains` counts capitals and `:empty` counts spaces.**
- **A selector has at most** 10,000 bytes, 30 parts between two commas and 16 levels of brackets. One from outside is refused beyond that.
- **Changing a page leaves the old nodes in its memory** until the page goes. After hundreds of thousands of changes, `html.parse(page.html())` makes it small again.
- **Building takes time**: a program with this package takes about 11 seconds to compile.

## Tests

`./test.sh` runs the tests and requires every line of the package to run. Some of what they do:

- **The standard's own tests** (html5lib-tests and web-platform-tests): all 7,042 of the tokenizer, and 3,890 of 3,904 of the tree. The other 14 are 6 that need a script to run and 8 about the browser's copy in `<selectedcontent>`. Four more tokenizer cases have half a letter of UTF-16, which can't be in a `String`, and four are about turning HTML into XML. x/net/html passes 3,693 of the 3,904; most of the others are processing instructions, which are new.
- **goquery**: 20,000 random searches, steps and changes on random pages, and the same answers. **scraper**: 2,615 more searches with `:is`, `:where` and others.
- **html5ever**: 3,000 random pages of odd tags. All but one the same, and there html5ever departs from the standard. 1.5 million more, and parse5 too, were compared while it was made.
- **ammonia**: 2,940 texts cleaned by both. The 620 where more or less stays are choices, all listed.
- **Attacks**: the 223 of DOMPurify's own tests and 744 more, each cleaned and read again in five surroundings, with and without scripts, looking for anything that the rules don't name. `interop/run.sh` does the same with random pages and another parser, JavaScript's parse5: 900,000 of them, and nothing was found.
- **Pages made to be slow or deep**, random ones, and random changes and selectors in each run.

Files made from the work of others are named in [NOTICE](NOTICE).

## License

[Apache License, Version 2.0](LICENSE).
