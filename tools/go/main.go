// Makes tests/data/search.txt, walk.txt and change.txt: random pages, and what
// goquery (with cascadia and golang.org/x/net/html) finds in them and makes of
// them: go run . ../../tests/data (and then tools/rust, for level4.txt)
//
// A line that starts with `<` is a page. The lines after it are cases on it, with
// a tab between their parts. An element is its number in the page, from 0.
package main

import (
	"bufio"
	"fmt"
	"math/rand"
	"os"
	"sort"
	"strings"

	"github.com/PuerkitoBio/goquery"
	"github.com/andybalholm/cascadia"
	"golang.org/x/net/html"
)

var r = rand.New(rand.NewSource(20261228))

func one(from ...string) string { return from[r.Intn(len(from))] }
func maybe(percent int) bool    { return r.Intn(100) < percent }

// ---------------------------------------------------------------- pages

var classes = []string{"a", "b", "big", "red", "a-b", "Big"}
var words = []string{"one", "two", "three", "poutine", "metro", "laval", "neige", "x"}

// In the order of their names: Go's parser sorts those of <a>, <em> and others.
func attributes(more ...string) string {
	list := more
	if maybe(25) {
		list = append(list, "id="+one("top", "main", "x1", "foot"))
	}
	if maybe(50) {
		names := []string{}
		for i := 0; i < 1+r.Intn(3); i++ {
			names = append(names, one(classes...))
		}
		list = append(list, `class="`+strings.Join(names, " ")+`"`)
	}
	if maybe(20) {
		list = append(list, "lang="+one("fr", "fr-CA", "en", "EN-us"))
	}
	if maybe(30) {
		list = append(list, `title="`+one("one two", "one", "One-two", "", "two-one", "two one")+`"`)
	}
	if maybe(15) {
		list = append(list, "data-n="+fmt.Sprint(r.Intn(4)))
	}
	sort.Strings(list)
	return strings.TrimRight(" "+strings.Join(list, " "), " ")
}

func piece(depth int) string {
	switch k := r.Intn(20); {
	case k < 5 || depth > 6:
		return one(words...) + one("", " ", "")
	case k == 5:
		return "<br" + attributes() + ">"
	case k == 6:
		return "<!--" + one(words...) + "-->"
	case k == 7:
		return "<ul" + attributes() + ">" + many("li", depth+1) + "</ul>"
	case k == 8:
		return "<table><tbody><tr" + attributes() + ">" + many("td", depth+1) + "</tr></tbody></table>"
	case k == 9:
		return "<input" + attributes() + " type=" + one("text", "checkbox checked", "radio", "checkbox disabled") + ">"
	case k == 10:
		return "<a" + attributes(`href="`+one("/a", "https://example.com/b", "#c")+`"`) + ">" + one(words...) + "</a>"
	case k == 11:
		return "<h" + fmt.Sprint(1+r.Intn(3)) + ">" + one(words...) + "</h" + "1>"
	case k == 12:
		return "<select" + one("", " disabled") + "><option selected>one</option><option>two</option></select>"
	case k == 13:
		return "<svg viewBox='0 0 1 1'><g" + attributes() + "><path d=M0 /></g></svg>"
	}
	name := one("div", "div", "section", "span", "em", "article")
	return "<" + name + attributes() + ">" + pieces(depth+1) + "</" + name + ">"
}

func many(name string, depth int) string {
	out := ""
	for i := 0; i < r.Intn(5); i++ {
		out += "<" + name + attributes() + ">" + pieces(depth+2) + "</" + name + ">"
	}
	return out
}

func pieces(depth int) string {
	out := ""
	for i := 0; i < r.Intn(6); i++ {
		out += piece(depth)
	}
	return out
}

func page() string {
	out := "<!DOCTYPE html><html" + one("", " lang=fr") + "><head><title>t</title></head><body>"
	for i := 0; i < 3+r.Intn(5); i++ {
		out += piece(0)
	}
	return out + "</body></html>"
}

// ---------------------------------------------------------------- selectors

func steps() string {
	return one("2", "1", "odd", "even", "2n+1", "3n", "-n+3", "n+2", "2n + 1", "-2n+5", "n", "0n+2", "-n-1", "+3n-2")
}

func simple(depth int) string {
	switch r.Intn(22) {
	case 0, 1, 2, 3:
		return "." + one(classes...)
	case 4:
		return "#" + one("top", "main", "x1", "foot")
	case 5:
		return "[" + one("title", "id", "class", "data-n", "href", "nothing") + "]"
	case 6, 7, 8:
		quote := one(`"`, "'")
		return "[" + one("title", "class", "href") + one("=", "~=", "|=", "^=", "$=", "*=") + quote + one("one", "two", "a", "b", "One", "one two", "/a", "http") + quote + one("", "", " i") + "]"
	case 9:
		return ":first-child"
	case 10:
		return ":last-child"
	case 11:
		return one(":only-child", ":only-of-type", ":first-of-type", ":last-of-type")
	case 12:
		return ":nth-child(" + steps() + ")"
	case 13:
		return ":nth-last-child(" + steps() + ")"
	case 14:
		return one(":nth-of-type(", ":nth-last-of-type(") + steps() + ")"
	case 15:
		return one(":empty", ":root")
	case 20:
		if level4 && depth < 2 {
			return one(":is(", ":where(") + list(depth+1, false) + ")"
		}
	case 16, 17:
		if depth < 2 {
			return ":not(" + list(depth+1, false) + ")"
		}
	case 18, 19:
		if depth < 1 {
			return ":has(" + list(depth+1, true) + ")"
		}
	}
	return "." + one(classes...)
}

// With what cascadia doesn't know: questions for Rust.
var level4 = false

// What only Go has. Not here, as cascadia does them otherwise than the standard:
// :lang() (it looks past the nearest language), :link and :enabled (for it, links
// are enabled, and <link> is a link).
func extra() string {
	return one(":contains(\"one\")", ":containsOwn(\"two\")", "input:enabled", ":disabled", ":checked", ":input",
		":haschild(.a)", "[title!=\"one\"]", ":contains(metro)")
}

func compound(depth int) string {
	out := one("", "", "div", "span", "li", "*", "a", "td", "ul", "em", "DIV", "path", "g", "input", "option")
	for i := 0; i < r.Intn(3); i++ {
		out += simple(depth)
	}
	if !level4 && depth == 0 && maybe(8) {
		if out == "" || !(out[0] >= 'a' && out[0] <= 'z') {
			// Alone, cascadia's :contains() picks texts too.
			out = "div" + strings.TrimPrefix(strings.TrimPrefix(out, "*"), "DIV")
		}
		out += extra()
	}
	if out == "" {
		out = simple(depth)
	}
	return out
}

func complex(depth int, starts bool) string {
	out := ""
	if starts && maybe(40) {
		out = one("> ", "+ ", "~ ")
	}
	out += compound(depth)
	// In :has(), cascadia lets `a > b` start outside of the element.
	for i := 0; (!starts || level4) && i < r.Intn(4-depth); i++ {
		out += one(" ", " ", " > ", ">", " + ", " ~ ", "~") + compound(depth)
	}
	return out
}

func list(depth int, starts bool) string {
	out := complex(depth, starts)
	for maybe(20) {
		out += one(", ", ",") + complex(depth, starts)
	}
	return out
}

// ---------------------------------------------------------------- answers

type book struct {
	doc *goquery.Document
	at  map[*html.Node]int
}

func open(text string) book {
	doc, err := goquery.NewDocumentFromReader(strings.NewReader(text))
	if err != nil {
		panic(err)
	}
	at := map[*html.Node]int{}
	for n := range doc.Nodes[0].Descendants() {
		if n.Type == html.ElementNode {
			at[n] = len(at)
		}
	}
	return book{doc, at}
}

func (b book) numbers(s *goquery.Selection) string {
	out := []string{}
	for _, n := range s.Nodes {
		if n.Type == html.ElementNode {
			out = append(out, fmt.Sprint(b.at[n]))
		}
	}
	return strings.Join(out, " ")
}

func selector() string {
	for {
		css := list(0, false)
		if _, err := cascadia.ParseGroup(css); level4 || err == nil {
			return css
		}
	}
}

func walk(b book, out *bufio.Writer) {
	first, second := selector(), one("div", ".a", "li", "ul", "span", ".b, .big", "body", "section")
	s := b.doc.Find(first)
	steps := []struct {
		name string
		to   func() *goquery.Selection
	}{
		{"children", func() *goquery.Selection { return s.Children() }},
		{"parent", func() *goquery.Selection { return s.Parent() }},
		{"parents", func() *goquery.Selection { return s.Parents() }},
		{"next", func() *goquery.Selection { return s.Next() }},
		{"next_all", func() *goquery.Selection { return s.NextAll() }},
		{"prev", func() *goquery.Selection { return s.Prev() }},
		{"prev_all", func() *goquery.Selection { return s.PrevAll() }},
		{"siblings", func() *goquery.Selection { return s.Siblings() }},
		{"closest", func() *goquery.Selection { return s.Closest(second) }},
		{"parents_until", func() *goquery.Selection { return s.ParentsUntil(second) }},
		{"next_until", func() *goquery.Selection { return s.NextUntil(second) }},
		{"prev_until", func() *goquery.Selection { return s.PrevUntil(second) }},
		{"filter", func() *goquery.Selection { return s.Filter(second) }},
		{"without", func() *goquery.Selection { return s.Not(second) }},
		{"having", func() *goquery.Selection { return s.Has(second) }},
		{"find", func() *goquery.Selection { return s.Find(second) }},
		{"and", func() *goquery.Selection { return s.Add(second) }},
		{"and_in", func() *goquery.Selection { return s.FilterNodes(b.doc.Find(second).Nodes...) }},
		{"first", func() *goquery.Selection { return s.First() }},
		{"last", func() *goquery.Selection { return s.Last() }},
	}
	step := steps[r.Intn(len(steps))]
	found := b.numbers(step.to())
	if found == "" && maybe(90) {
		walk(b, out)
		return
	}
	fmt.Fprintf(out, "%s\t%s\t%s\t%s\n", step.name, first, second, found)
}

// goquery puts the last attribute where it removed one: not a thing to copy.
func moves(s *goquery.Selection, name string) bool {
	for _, n := range s.Nodes {
		for i, a := range n.Attr {
			if a.Key == name && i < len(n.Attr)-2 {
				return true
			}
		}
	}
	return false
}

func change(text string, out *bufio.Writer) {
	b := open(text)
	line := ""
	for i := 0; i < 1+r.Intn(3); i++ {
		css := one("div", "span", "li", ".a", ".b", "em", "ul", "section > *", "[title]", "td", "a")
		s := b.doc.Find("body").Find(css)
		name := one("add_class", "remove_class", "toggle_class", "set_attr", "remove_attr", "set_text", "set_html", "append", "prepend",
			"before", "after", "replace", "wrap", "wrap_all", "wrap_inner", "empty", "remove")
		value := one("<b>new</b>", "text", "<i>1</i>2<u>3</u>", "a &amp; b")
		switch name {
		case "add_class", "remove_class", "toggle_class":
			value = one("a", "new", "a new", "b big")
		case "set_attr", "remove_attr":
			value = one("title", "id", "data-new")
		case "set_text":
			value = one("1 < 2 & 3", "text")
		case "wrap", "wrap_all", "wrap_inner":
			value = one("<div></div>", "<div class=w><p></p></div>")
		}
		if name == "remove_class" || name == "toggle_class" {
			if moves(s, "class") {
				continue
			}
		} else if name == "remove_attr" && moves(s, value) {
			continue
		}
		switch name {
		case "add_class":
			s.AddClass(value)
		case "remove_class":
			s.RemoveClass(value)
		case "toggle_class":
			s.ToggleClass(value)
		case "set_attr":
			s.SetAttr(value, `"<v>"`)
		case "remove_attr":
			s.RemoveAttr(value)
		case "set_text":
			s.SetText(value)
		case "set_html":
			s.SetHtml(value)
		case "append":
			s.AppendHtml(value)
		case "prepend":
			s.PrependHtml(value)
		case "before":
			s.BeforeHtml(value)
		case "after":
			s.AfterHtml(value)
		case "replace":
			s.ReplaceWithHtml(value)
		case "wrap":
			s.WrapHtml(value)
		case "wrap_all":
			s.WrapAllHtml(value)
		case "wrap_inner":
			s.WrapInnerHtml(value)
		case "empty":
			s.Empty()
		case "remove":
			s.Remove()
		}
		line += name + "\t" + css + "\t" + value + "\t"
	}
	made, err := b.doc.Html()
	if err != nil || line == "" {
		// Go doesn't write a <br> with something in it.
		change(text, out)
		return
	}
	made = strings.ReplaceAll(strings.ReplaceAll(made, "<br/>", "<br>"), "&#34;", "&quot;")
	fmt.Fprintf(out, "%s%s\n", line, strings.ReplaceAll(made, `"/>`, `">`))
}

func file(folder, name string) (*bufio.Writer, func()) {
	f, err := os.Create(folder + "/" + name)
	if err != nil {
		panic(err)
	}
	w := bufio.NewWriter(f)
	return w, func() { w.Flush(); f.Close() }
}

func main() {
	search, end1 := file(os.Args[1], "search.txt")
	walks, end2 := file(os.Args[1], "walk.txt")
	changes, end3 := file(os.Args[1], "change.txt")
	defer end1()
	defer end2()
	defer end3()
	for i := 0; i < 200; i++ {
		text := page()
		b := open(text)
		fmt.Fprintln(search, text)
		for j := 0; j < 40; {
			css := selector()
			found := b.numbers(b.doc.Find(css))
			// Most random selectors find nothing: few of those are enough.
			if found != "" || maybe(10) {
				fmt.Fprintf(search, "%s\t%s\n", css, found)
				j++
			}
		}
		fmt.Fprintln(walks, text)
		for j := 0; j < 15; j++ {
			walk(b, walks)
		}
		fmt.Fprintln(changes, text)
		for j := 0; j < 5; j++ {
			change(text, changes)
		}
	}

	// Only the questions: tools/rust adds the answers.
	level4 = true
	questions, end4 := file(os.Args[1], "level4.txt")
	defer end4()
	for i := 0; i < 100; i++ {
		fmt.Fprintln(questions, page())
		for j := 0; j < 200; j++ {
			fmt.Fprintln(questions, selector())
		}
	}
}
