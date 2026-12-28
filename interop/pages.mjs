// Writes pages that try to get something past the cleaner, one a line, as JSON.
//
//   node pages.mjs HOW_MANY SEED FILE

import fs from "node:fs";

// ---------------------------------------------------------------- at random, the same for the same seed

let x = BigInt(process.argv[3]);
const M = (1n << 64n) - 1n;
function below(n) { x ^= (x << 13n) & M; x ^= x >> 7n; x ^= (x << 17n) & M; return Number((x >> 20n) % BigInt(n)); }
const one = (l) => l[below(l.length)];

// ---------------------------------------------------------------- the pieces

const TAGS = "a b p div table tr td tbody caption col colgroup thead svg math mi mo mtext mglyph malignmark desc foreignObject title style script template li ul form button nobr h1 h2 textarea frameset frame body html head br input annotation-xml font x-y noscript iframe image img ruby rt pre dd dt i em marquee object embed hr span u th meta link base center listing xmp noframes noembed select option optgroup plaintext details summary video audio source track set animate use path x-a b< a/ search dialog math:mi svg:script isindex keygen selectedcontent".split(" ");
const BITS = ["x", " ", "&amp;", "&", "&lt;", "&lt", "&gt;", "<!--", "-->", "--!>", "<!-->", "<!--->", "\0", "\n", "é", "<", ">", "\"", "'", "`", "=", "/", "<![CDATA[", "]]>", "<!DOCTYPE html>", "<!", "</", "<?", "?>", "<?xml ", "<img src=x onerror=x()>", "</style><img src=x onerror=x()>", "</title><script>x()</script>", "&lt;script&gt;", "<script>x()</script>", "\u2028", "<!--<script>", "</script>", "\r", "\f", "\t"];
const ATTR = [" id=a", " class='a b'", " id='\"><img src=x onerror=x()>'", " href=javascript:x()", " href='java\tscript:x()'", " href=/a", " href='&#x6A;avascript:x()'", " src=x", " src=data:text/html,x", " src=data:image/svg+xml,x", " src='data:image/png;base64,AAAA'", " src=https://example.com/", " onclick=x()", " onerror=x()", " title='</p><img src=x onerror=x()>'", " title='<b'", " alt='`><script>x()</script>'", " style='color:red;background:url(javascript:x())'", " style='color:expression(x())'", " encoding=text/html", " type=hidden", " xlink:href=javascript:x()", " xmlns=http://www.w3.org/1999/xhtml", " srcdoc='<script>x()</script>'", " action=javascript:x()", " formaction=javascript:x()", " target=_blank", " rel=opener", " data-x='\"'", " name=body", "/", " \0onclick=x()", " title=\"\n\"", " title='&quot;>'", " is=x", " cite=javascript:x()", " datetime='\"'", " href='//example.com'", " href=' &#1;javascript:x()'", " ping=x", " poster=javascript:x()"];

// ---------------------------------------------------------------- the pages

const n = +process.argv[2];
const out = [];
for (let i = 0; i < n; i++) {
  const few = Array.from({ length: 2 + below(7) }, () => one(TAGS));
  let p = "";
  for (let k = 1 + below(22); k > 0; k--) {
    const w = below(10);
    if (w < 5) { p += "<" + one(few); while (below(3) === 0) p += one(ATTR); p += below(30) ? ">" : ""; }
    else if (w < 7) p += "</" + one(few) + ">";
    else p += one(BITS);
  }
  out.push(JSON.stringify(p));
}
fs.writeFileSync(process.argv[4], out.join("\n") + "\n");
