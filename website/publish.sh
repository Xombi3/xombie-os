#!/bin/sh
# Copy the website's scripts to the gh-pages branch and push it: publish.sh <gh-pages folder>
set -e
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1/site"
cp "$here/xombie-site.js" "$1/site/"
if [ -d "$here/demo" ]; then rm -rf "$1/site/demo"; cp -r "$here/demo" "$1/site/demo"; fi
cd "$1"
git add -A site
git diff --cached --quiet || git commit -qm "Website script"
git push -q origin HEAD:gh-pages
