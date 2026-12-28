// Asks Rust's scraper (html5ever and Servo's selectors inside) the questions of
// tests/data/search.txt, and tells where its answers are others than Go's. Then it
// answers the questions that tools/go put in level4.txt:
// cargo run --release --bin search -- ../../tests/data

use scraper::{Html, Selector};
use std::collections::HashMap;

struct Page {
    page: Html,
    at: HashMap<ego_tree::NodeId, usize>,
}

impl Page {
    fn read(text: &str) -> Page {
        let page = Html::parse_document(text);
        let all = Selector::parse("*").unwrap();
        let at = page.select(&all).enumerate().map(|(i, e)| (e.id(), i)).collect();
        Page { page, at }
    }

    fn answer(&self, css: &str) -> Option<String> {
        let selector = Selector::parse(css).ok()?;
        let found: Vec<String> = self.page.select(&selector).map(|e| self.at[&e.id()].to_string()).collect();
        Some(found.join(" "))
    }
}

fn check(text: &str) {
    let mut page = Page::read("");
    let (mut same, mut others, mut unread) = (0, 0, 0);
    for line in text.lines() {
        if line.starts_with('<') {
            page = Page::read(line);
            continue;
        }
        let (css, wanted) = line.split_once('\t').unwrap();
        match page.answer(css) {
            None => unread += 1,
            Some(found) if found == wanted => same += 1,
            Some(found) => {
                others += 1;
                println!("{css}: {found} and not {wanted}\n{}", page.page.html());
            }
        }
    }
    println!("{same} the same, {others} others, {unread} that it doesn't read");
}

// At most 40 answers for a page, and few that find nothing.
fn answered(text: &str) -> String {
    let mut out = String::new();
    let mut page = Page::read("");
    let (mut some, mut none) = (0, 0);
    for line in text.lines() {
        let css = line.split('\t').next().unwrap();
        if line.starts_with('<') {
            page = Page::read(line);
            out += &format!("{line}\n");
            (some, none) = (0, 0);
        } else if let Some(found) = page.answer(css) {
            let few = if found.is_empty() { &mut none } else { &mut some };
            *few += 1;
            if *few <= if found.is_empty() { 4 } else { 36 } {
                out += &format!("{css}\t{found}\n");
            }
        }
    }
    out
}

fn main() {
    let folder = std::env::args().nth(1).unwrap();
    let read = |name: &str| std::fs::read_to_string(format!("{folder}/{name}")).unwrap();
    check(&read("search.txt"));
    std::fs::write(format!("{folder}/level4.txt"), answered(&read("level4.txt"))).unwrap();
}
