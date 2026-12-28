// The same work as bench/speed.bx, with scraper (html5ever inside) and ammonia:
// cargo run --release -- FOLDER-OF-pages.py

use scraper::{Html, Selector};
use std::collections::HashMap;
use std::hint::black_box;
use std::time::Instant;

const PAGES: [&str; 5] = ["small", "article", "shop", "table", "mistakes"];

// The best of several times, in microseconds.
fn timed(what: &str, times: usize, mut work: impl FnMut() -> usize) {
    let mut best = f64::MAX;
    let mut count = 0;
    for _ in 0..times {
        let start = Instant::now();
        count = work();
        best = best.min(start.elapsed().as_nanos() as f64 / 1000.0);
    }
    println!("{what}|Rust|{best}|{count}");
}

fn find(page: &Html, css: &str) {
    let some = Selector::parse(css).unwrap();
    timed(&format!("find `{css}`"), 50, || page.select(&some).count());
}

fn main() {
    let folder = std::env::args().nth(1).unwrap();
    let texts: HashMap<&str, String> = PAGES
        .iter()
        .map(|name| (*name, std::fs::read_to_string(format!("{folder}/{name}.html")).unwrap()))
        .collect();

    // ---- reading and writing

    for name in PAGES {
        let text = &texts[name];
        timed(&format!("read: {name}"), 20, || {
            black_box(Html::parse_document(text));
            0
        });
    }
    for name in ["article", "shop", "table"] {
        let page = Html::parse_document(&texts[name]);
        timed(&format!("write: {name}"), 20, || {
            black_box(page.html());
            0
        });
    }

    // ---- searching

    let shop = Html::parse_document(&texts["shop"]);
    find(&shop, ".card");
    find(&shop, "main .card > .card-body a[href]");
    find(&shop, "div:nth-child(2n+1):not(:last-child)");
    find(&shop, ".card:has(button)");
    find(&Html::parse_document(&texts["table"]), "tr td:last-child");

    let [card, title, price, link, h1] = [".card", "h3", ".price", "a", "h1"].map(|css| Selector::parse(css).unwrap());
    timed("title, price and link of each card", 20, || {
        let mut size = 0;
        for one in shop.select(&card) {
            size += one.select(&title).flat_map(|n| n.text()).map(str::len).sum::<usize>();
            size += one.select(&price).flat_map(|n| n.text()).map(str::len).sum::<usize>();
            size += one.select(&link).next().and_then(|n| n.attr("href")).map_or(0, str::len);
        }
        size
    });
    timed("the first `h1` of a small page, read for it", 50, || {
        let page = Html::parse_document(&texts["small"]);
        let found = page.select(&h1).next().map_or(0, |n| n.text().map(str::len).sum());
        found
    });

    // ---- cleaning; scraper doesn't change a page

    let cleaner = ammonia::Builder::default();
    for name in ["small", "article", "shop", "mistakes"] {
        let text = &texts[name];
        timed(&format!("clean: {name}"), 20, || {
            black_box(cleaner.clean(text).to_string());
            0
        });
    }
}
