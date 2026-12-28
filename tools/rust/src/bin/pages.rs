// Writes tests/data/random.txt: pages of random tags, and what Rust's html5ever
// (through scraper) reads in them; each line [page, its HTML], as JSON:
// cargo run --release --bin pages -- ../../tests/data/random.txt [how many] [seed]

const TAGS: &[&str] = &[
    "a", "b", "p", "div", "table", "tr", "td", "tbody", "caption", "col", "colgroup", "thead", "svg", "math", "mi",
    "desc", "foreignObject", "title", "style", "script", "template", "li", "ul", "form", "button", "nobr", "h1", "h2",
    "textarea", "frameset", "frame", "body", "html", "head", "br", "input", "annotation-xml", "font", "x-y", "noscript",
    "iframe", "image", "ruby", "rt", "rp", "rb", "pre", "dd", "dt", "i", "em", "marquee", "object", "hr", "span", "u",
    "address", "th", "tfoot", "param", "meta", "link", "center", "mtext", "circle", "xmp", "noframes", "listing", "select",
    "option", "optgroup",
];
const BITS: &[&str] = &[
    "x", " ", "&amp;", "&", "&lt", "<!--", "-->", "\u{0}", "\n", "é", "<", ">", "\"", "'", "=", "/", "<![CDATA[", "]]>",
    "<!DOCTYPE html>", "<!", "</", "&notit;", "&#x80;", "\r\n",
];
// In the order that scraper gives them back in, whatever the page's was.
const ATTRIBUTES: &[&str] = &[
    " a=\"&quot;\"", " B", " class='a b'", " color=red", " definitionurl=x", " encoding=text/html", " href=/a", " id=a",
    " id=c", " title='&lt;b'", " type=hidden", " viewbox=1", "/",
];

struct Dice(u64);

impl Dice {
    fn below(&mut self, n: usize) -> usize {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 20) as usize % n
    }

    fn one<'a>(&mut self, from: &[&'a str]) -> &'a str {
        from[self.below(from.len())]
    }
}

fn main() {
    let mut args = std::env::args().skip(1);
    let file = args.next().unwrap();
    let count: usize = args.next().map_or(3000, |n| n.parse().unwrap());
    let mut dice = Dice(args.next().map_or(1534, |n| n.parse().unwrap()));
    let mut out = String::new();
    for _ in 0..count {
        let mut page = String::new();
        if dice.below(2) == 0 {
            page += "<!DOCTYPE html>";
        }
        // A few names only, so that they meet.
        let few: Vec<&str> = (0..2 + dice.below(8)).map(|_| dice.one(TAGS)).collect();
        for _ in 0..1 + dice.below(24) {
            let kind = dice.below(10);
            if kind < 6 {
                let tag = dice.one(&few);
                page += "<";
                page += tag;
                if tag == "html" || tag == "body" {
                    // These two get what a second tag has: one name, for the order.
                    page += dice.one(&["", " id=a", " id=c"]);
                } else if dice.below(3) == 0 {
                    for one in ATTRIBUTES {
                        if dice.below(5) == 0 {
                            page += one;
                        }
                    }
                }
                page += ">";
            } else if kind < 8 {
                page += "</";
                page += dice.one(&few);
                page += ">";
            } else {
                page += dice.one(BITS);
            }
        }
        let html = scraper::Html::parse_document(&page).html();
        out += &serde_json::to_string(&[&page, &html]).unwrap();
        out += "\n";
    }
    std::fs::write(file, out).unwrap();
}
