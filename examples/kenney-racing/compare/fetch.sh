#!/bin/sh
# Gets the original (three.js port by mrdoob, MIT; art by Kenney, CC0) at the commit this demake was measured against.
cd "$(dirname "$0")" && [ -d ref ] || git clone -q https://github.com/mrdoob/Starter-Kit-Racing ref
git -C ref checkout -q 40942fbcefc833a80db6583040fcba27e0e7e6c1 && npm install --silent && echo "original ready"
