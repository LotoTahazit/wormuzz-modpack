#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Regression guard: site visitor counters must use Worker KV /api/ver.

Fails the deploy if COUNTERS binding or /api/ver wiring is missing.
External page-views-api.ratneshc.com is dead (HTTP 402) — never bring it back.
"""
from __future__ import print_function

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WRANGLER = os.path.join(HERE, "wrangler.toml")
INDEX_JS = os.path.join(HERE, "src", "index.js")
SITE_HTML = os.path.join(ROOT, "installer", "Сайт", "index.html")


def read(path):
    with open(path, "rb") as f:
        return f.read().decode("utf-8")


def main():
    errors = []

    if not os.path.isfile(WRANGLER):
        errors.append("missing wrangler.toml")
    else:
        wt = read(WRANGLER)
        if 'binding = "COUNTERS"' not in wt and "binding = 'COUNTERS'" not in wt:
            errors.append("wrangler.toml: COUNTERS kv binding missing")
        if "63edfd6e8e0f4d38bd3839fed678f0dc" not in wt:
            errors.append("wrangler.toml: COUNTERS namespace id missing/changed")
        if "[[kv_namespaces]]" not in wt:
            errors.append("wrangler.toml: [[kv_namespaces]] block missing")

    if not os.path.isfile(INDEX_JS):
        errors.append("missing src/index.js")
    else:
        js = read(INDEX_JS)
        if "/api/ver" not in js:
            errors.append("index.js: /api/ver handler missing")
        if "handleCounter" not in js:
            errors.append("index.js: handleCounter missing")
        if "env.COUNTERS" not in js:
            errors.append("index.js: env.COUNTERS usage missing")

    if not os.path.isfile(SITE_HTML):
        errors.append("missing installer/Сайт/index.html")
    else:
        html = read(SITE_HTML)
        if "page-views-api.ratneshc.com" in html:
            errors.append("index.html: dead external page-views-api must not be used")
        if "fetch('/api/ver')" not in html and 'fetch("/api/ver")' not in html:
            errors.append("index.html: footer must fetch('/api/ver')")

    if errors:
        print("COUNTERS invariant FAIL:")
        for e in errors:
            print(" -", e)
        return 1

    print("COUNTERS invariant PASS: KV binding + /api/ver wiring present")
    return 0


if __name__ == "__main__":
    sys.exit(main())
