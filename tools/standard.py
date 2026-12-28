"""
Writes the standard's own tests as BinX's tests read them:

    python3 tools/standard.py <html5lib-tests> <web-platform-tests>

tests/data/tokens.txt: a case in a line, [input, state, last start tag, the
tokens as text], as JSON. From github.com/html5lib/html5lib-tests, commit
c5495c539ca8a79c3c5107f5f14010bcff9a35d5 (MIT).

tests/data/trees.txt: [file, input, the element around it, "on", "off" or
"both" (scripts), the tree as text]. From github.com/web-platform-tests/wpt,
html/syntax/parsing/resources, commit 9af3c02fff5c848c059e5377c911b5480f4da2b1
(BSD-3-Clause).

A text with half a surrogate can't be in a BinX String: such cases are left out
and counted.
"""

import glob
import json
import os
import re
import sys

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data")


def is_text(s):
    try:
        s.encode("utf-8")
        return True
    except UnicodeEncodeError:
        return False


def unescape(s):
    return re.sub(r"\\u([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), s)


def token(t):
    kind = t[0]
    if kind == "DOCTYPE":
        absent = lambda s: "-" if s is None else '"' + s + '"'
        return "!" + (t[1] or "") + " " + absent(t[2]) + " " + absent(t[3]) + (" ok" if t[4] else " quirky")
    if kind == "StartTag":
        attrs = "".join("\t" + k + "=" + v for k, v in sorted(t[2].items()))
        return "<" + t[1] + attrs + (" /" if len(t) > 3 and t[3] else "")
    if kind == "EndTag":
        return "/" + t[1]
    if kind == "Comment":
        return "#" + t[1]
    if kind == "ProcessingInstruction":
        return "?" + t[1] + " " + t[2]
    assert kind == "Character"
    return "'" + t[1]


def tokens(folder):
    lines, left = [], 0
    for path in sorted(glob.glob(os.path.join(folder, "tokenizer", "*.test"))):
        if path.endswith("xmlViolation.test"):
            continue
        for case in json.load(open(path, encoding="utf-8"))["tests"]:
            more = unescape if case.get("doubleEscaped") else lambda s: s
            text = more(case["input"])
            want = more("\n".join(token(t) for t in case["output"]))
            for state in case.get("initialStates", ["Data state"]):
                if is_text(text):
                    lines.append([text, state, case.get("lastStartTag", ""), want])
                else:
                    left += 1
    return lines, left


def trees(folder):
    lines = []
    for path in sorted(glob.glob(os.path.join(folder, "html/syntax/parsing/resources/*.dat"))):
        text = open(path, encoding="utf-8", newline="").read()
        name = os.path.basename(path)[:-4]
        for case in re.split(r"(?:^|\n\n)(?=#description\n|(?<!#description\n)#data\n)", text):
            if "#data\n" not in case:
                assert case.strip() == "", case
                continue
            data, rest = re.search(r"#data\n(.*?)\n?#errors\n(.*)", case, re.S).groups()
            around = re.search(r"^#document-fragment\n(.*)\n", rest, re.M)
            script = re.search(r"^#script-(on|off)\n", rest, re.M)
            want = re.search(r"^#document\n(.*)", rest, re.S | re.M).group(1).rstrip("\n")
            lines.append([name, data, around.group(1) if around else "", script.group(1) if script else "both", want])
    return lines


def write(name, lines):
    with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
        for line in lines:
            f.write(json.dumps(line, ensure_ascii=True) + "\n")


cases, left = tokens(sys.argv[1])
write("tokens.txt", cases)
print(len(cases), "cases of tokens;", left, "left out: half a surrogate")
cases = trees(sys.argv[2])
write("trees.txt", cases)
print(len(cases), "cases of trees")
