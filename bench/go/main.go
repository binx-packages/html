// The same work as bench/speed.bx, with golang.org/x/net/html, goquery and
// bluemonday: go run . FOLDER-OF-pages.py
package main

import (
	"fmt"
	"os"
	"strings"
	"time"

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

func elements(n *html.Node) int {
	count := 0
	for d := range n.Descendants() {
		if d.Type == html.ElementNode {
			count++
		}
	}
	return count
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
	for _, name := range pages {
		text := texts[name]
		var doc *html.Node
		timed("read: "+name, 20, func() int {
			doc, _ = html.Parse(strings.NewReader(text))
			return 0
		})
		timed("elements: "+name, 1, func() int { return elements(doc) })
	}
}
