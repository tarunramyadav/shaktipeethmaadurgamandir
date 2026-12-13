#!/bin/sh
# Rebuild the public site from tools/index.html + tools/snapshot.json and replace the site files in the repo root.
set -e
cd "$(dirname "$0")/.."
rm -rf /tmp/mdm-site /tmp/mdm-visitor
python3 tools/build.py --site . --out /tmp/mdm-site --visitor-out /tmp/mdm-visitor --netlify
find . -mindepth 1 -maxdepth 1 ! -name .git ! -name tools ! -name media ! -name README.md ! -name .nojekyll ! -name CNAME ! -name CLAUDE.md ! -name .github -exec rm -rf {} +
cp -r /tmp/mdm-site/. .
echo "deployed into $(pwd)"
