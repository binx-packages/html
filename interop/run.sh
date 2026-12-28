#!/bin/sh
# Cleans pages made to get something past the cleaner, and reads what comes out
# with JavaScript's parse5, which knows nothing of this package: no element,
# attribute or address may be there that the rules don't allow.
#
#   ./run.sh [how many pages] [seed]
#
# It needs Node.js, and takes parse5 from npm.
set -e
cd "$(dirname "$0")"

many=${1:-100000}
seed=${2:-7}

[ -d node_modules ] || npm install --silent --no-audit --no-fund --ignore-scripts
mkdir -p out

node pages.mjs "$many" "$seed" out/pages.txt
binx run clean.bx out/pages.txt out/cleaned.txt
node look.mjs out/pages.txt out/cleaned.txt
