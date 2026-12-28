# Contributing to html

Thanks for helping! html is BinX's package for reading, searching, changing, writing and cleaning HTML.

## Reporting a problem or an idea

Questions and open-ended ideas go to the [discussions board](https://github.com/orgs/binx-lang/discussions), shared by every BinX repository. For a bug or a concrete change, use the issue forms: they ask for what's needed to act on it (the HTML, what you did with it, what you expected, `binx --version`). Search the issues first; it may already be there.

**HTML that gets something past the cleaner**, or that crashes or hangs the package, goes to GitHub's private [Report a vulnerability](https://github.com/binx-packages/html/security/advisories/new) form, never a public issue.

## Pull requests

Every change comes with a test, and `./test.sh` passes: it runs the tests and requires every line of the package to run. Format with `binx fmt`, and say what changed in the README.

Three rules come before all others:

- **The standard is right**, in its text of today: <https://html.spec.whatwg.org/multipage/parsing.html>. Browsers and other packages are sometimes behind it, and so is anybody's memory: read the step before changing it.
- **No page may be slow**, whoever made it. What goes through all of a page for each of its elements is a way to stop a server: `tests/hostile_test.bx` has pages for that, and a new step gets one.
- **The cleaner writes only what a rule names.** Nothing goes over because it isn't known to be bad.

And the package needs no permission: `binx check --permissions html.bx` says that nothing reaches files or the network.

- A change to reading (`reading/`) also runs against more random pages than the repository has: `cargo run --release --bin pages -- random.txt 200000 7` in `tools/rust`, and the file in place of `tests/data/random.txt`. Where html5ever and the package differ, the standard decides.
- A change to cleaning (`cleaning/`) also runs `interop/run.sh 300000 11`: random pages, cleaned here and read by another parser. After a change of the usual rules, `tools/usual.bx` writes `cleaning/usual.bx` again.
- A change to selectors or to steps (`selecting/`, `document/`) goes with more cases from `tools/go`, which says at its top how to run it.
- A change that touches speed comes with the numbers of `bench/run.sh` before and after.

The files of `tests/data/`, `names/` and `cleaning/usual.bx` are written by the programs in `tools/`. Don't edit them by hand.

`reading/building.bx` is one long function on purpose: it's the loop that every byte of a page goes through, and BinX makes it fast only as one. What isn't in the loop goes to the files beside it.

For anything bigger than a fix, open an issue first. One pull request per change.

Everything else (how to behave, what makes a good change) is in the [BinX contributing guide](https://github.com/binx-lang/compiler/blob/main/CONTRIBUTING.md).

## License of contributions

This repository is licensed under the [Apache License, Version 2.0](LICENSE). By sending a pull request, you agree that your contribution is licensed the same way (section 5 of the license), including its patent grant. Only send code you wrote yourself, or code whose license allows it.
