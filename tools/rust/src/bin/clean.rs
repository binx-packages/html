// Writes tests/data/clean.txt: what Rust's ammonia, as it is, leaves of the HTML
// in attacks.txt and trees.txt; each line [HTML, what is left], as JSON:
// cargo run --release --bin clean -- ../../tests/data

fn main() {
    let folder = std::env::args().nth(1).unwrap();
    let mut out = String::new();
    for name in ["attacks.txt", "trees.txt"] {
        let text = std::fs::read_to_string(format!("{folder}/{name}")).unwrap();
        for line in text.lines() {
            let case: Vec<String> = serde_json::from_str(line).unwrap();
            let left = ammonia::clean(&case[1]);
            out += &serde_json::to_string(&[&case[1], &left]).unwrap();
            out += "\n";
        }
    }
    std::fs::write(format!("{folder}/clean.txt"), out).unwrap();
}
