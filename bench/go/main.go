// The same work as bench/speed.bx, with golang.org/x/net/html, goquery and
// bluemonday: go run . FOLDER-OF-pages.py
package main

import (
	"fmt"
	"io"
	"os"
	"strings"
	"time"

	"github.com/PuerkitoBio/goquery"
	"github.com/andybalholm/cascadia"
	"github.com/microcosm-cc/bluemonday"
	"golang.org/x/net/html"
)

var pages = []string{"small", "article", "shop", "table", "mistakes"}

// The best of several times, in microseconds.
func timed(what string, times int, work func() int) {
	best := time.Hour
	count := 0
	for i := 0; i < times; i++ {
		start := time.Now()
		count = work()
		if took := time.Since(start); took < best {
			best = took
		}
	}
	fmt.Printf("%s|Go|%f|%d\n", what, float64(best.Nanoseconds())/1000, count)
}

func read(text string) *goquery.Document {
	doc, err := goquery.NewDocumentFromReader(strings.NewReader(text))
	if err != nil {
		panic(err)
	}
	return doc
}

func main() {
	texts := map[string]string{}
	for _, name := range pages {
		b, err := os.ReadFile(os.Args[1] + "/" + name + ".html")
		if err != nil {
			panic(err)
		}
		texts[name] = string(b)
	}

	// ---- reading and writing

	for _, name := range pages {
		text := texts[name]
		timed("read: "+name, 20, func() int {
			_, _ = html.Parse(strings.NewReader(text))
			return 0
		})
	}
	for _, name := range []string{"article", "shop", "table"} {
		doc, _ := html.Parse(strings.NewReader(texts[name]))
		timed("write: "+name, 20, func() int {
			var out strings.Builder
			_ = html.Render(&out, doc)
			return 0
		})
	}

	// ---- searching

	shop := read(texts["shop"])
	find := func(doc *goquery.Document, css string) {
		some := cascadia.MustCompile(css)
		timed("find `"+css+"`", 50, func() int { return doc.FindMatcher(some).Length() })
	}
	find(shop, ".card")
	find(shop, "main .card > .card-body a[href]")
	find(shop, "div:nth-child(2n+1):not(:last-child)")
	find(shop, ".card:has(button)")
	find(read(texts["table"]), "tr td:last-child")

	timed("title, price and link of each card", 20, func() int {
		size := 0
		shop.Find(".card").Each(func(_ int, card *goquery.Selection) {
			size += len(card.Find("h3").Text()) + len(card.Find(".price").Text()) + len(card.Find("a").AttrOr("href", ""))
		})
		return size
	})
	timed("the first `h1` of a small page, read for it", 50, func() int {
		return len(read(texts["small"]).Find("h1").First().Text())
	})

	// ---- changing

	timed("a class and an attribute on each link, in a copy", 20, func() int {
		page := goquery.CloneDocument(shop)
		links := page.Find("a")
		links.AddClass("seen")
		links.SetAttr("rel", "nofollow")
		return links.Length()
	})

	// ---- cleaning

	policy := bluemonday.UGCPolicy()
	for _, name := range []string{"small", "article", "shop", "mistakes"} {
		text := texts[name]
		timed("clean: "+name, 20, func() int {
			_, _ = io.WriteString(io.Discard, policy.Sanitize(text))
			return 0
		})
	}
}
