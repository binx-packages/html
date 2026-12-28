// The same work as bench/speed.bx, with scraper (html5ever inside) and ammonia:
// cargo run --release -- FOLDER-OF-pages.py

use scraper::Html;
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

fn main() {
    let folder = std::env::args().nth(1).unwrap();
    for name in PAGES {
        let text = std::fs::read_to_string(format!("{folder}/{name}.html")).unwrap();
        let mut doc = Html::new_document();
        timed(&format!("read: {name}"), 20, || {
            doc = Html::parse_document(&text);
            0
        });
        timed(&format!("elements: {name}"), 1, || {
            doc.tree.nodes().filter(|n| n.value().is_element()).count()
        });
    }
}
