// Reads with parse5 what the package cleaned, and looks for what the rules
// don't allow: whatever is there is there in a browser too.
//
//   node look.mjs PAGES CLEANED

import fs from "node:fs";
import { parse, parseFragment, defaultTreeAdapter as T, html } from "parse5";

const NEVER = new Set("script style svg math template title textarea xmp noembed noframes noscript plaintext object embed form input button select option optgroup frameset frame meta link base applet video audio foreignobject keygen mi mo mtext annotation-xml set animate use param marquee dialog".split(" "));
const ATTRS = new Set("href rel title lang dir alt src width height cite datetime colspan rowspan span start reversed type value align open headers scope loading srcset name id class style target data-x sandbox abbr".split(" "));

let bad = 0, elements = 0, shown = 0;
const src = fs.readFileSync(process.argv[2], "utf8").trimEnd().split("\n");
const got = fs.readFileSync(process.argv[3], "utf8").trimEnd().split("\n");
if (src.length !== got.length) throw "length";
const seenAttr = {}, seenTag = {};

function walk(node, top, wide, why) {
  for (const c of node.childNodes || []) {
    if (c.tagName) {
      elements++;
      if (!top.includes(c)) {
        seenTag[c.tagName] = (seenTag[c.tagName] || 0) + 1;
        if (NEVER.has(c.tagName.toLowerCase()) || c.namespaceURI !== html.NS.HTML || (c.tagName === "iframe" && !wide)) why.push(c.tagName);
        for (const a of c.attrs) {
          seenAttr[a.name] = (seenAttr[a.name] || 0) + 1;
          if (!ATTRS.has(a.name) || /^on/.test(a.name)) why.push(a.name);
          const v = a.value.replace(/[\0-\x20\u2028]/g, "").toLowerCase();
          if (["href", "src", "cite"].includes(a.name) && /^[a-z+.-]*:/.test(v) && !/^(https?:|mailto:|tel:|data:image\/png)/.test(v)) why.push(a.name + "=" + v);
          if (a.name === "style" && /url|expression/.test(v)) why.push("style=" + v);
          if (a.name === "id" && wide && !v.startsWith("u-")) why.push("id=" + v);
        }
      }
    } else if (c.nodeName === "#comment" && !wide) why.push("comment");
    if (c.content) walk(c.content, top, wide, why);
    walk(c, top, wide, why);
  }
}

// Where the result is put: a parser reads the same text otherwise in each.
const CTX = ["div", "td", "p", "select", "table", "a", "button", "li"];
for (let i = 0; i < src.length; i++) {
  const three = JSON.parse(got[i]);
  for (let k = 0; k < 3; k++) {
    const why = [];
    for (const scriptingEnabled of [true, false]) {
      walk(parseFragment(T.createElement(CTX[i % CTX.length], html.NS.HTML, []), three[k], { scriptingEnabled }), [], k === 1, why);
      const d = parse(three[k], { scriptingEnabled });
      const h = d.childNodes.find((c) => c.tagName === "html");
      if (h.attrs.length || h.childNodes[0].childNodes.length) why.push("head");
      walk(h.childNodes[1], [], k === 1, why);
      if (k === 2 && (h.childNodes[1].childNodes || []).some((c) => c.tagName)) why.push("tag in text");
    }
    if (why.length) { bad++; if (shown++ < 12) console.log(k, why.slice(0, 4).join(","), "\n  ", src[i], "\n  ", JSON.stringify(three[k])); }
  }
}
console.log(src.length, "pages,", elements, "elements looked at,", bad, "bad");
console.log("elements:", Object.keys(seenTag).sort().join(" "));
console.log("attributes:", Object.keys(seenAttr).sort().join(" "));
process.exit(bad ? 1 : 0);
