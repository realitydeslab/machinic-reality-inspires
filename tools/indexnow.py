#!/usr/bin/env python3
"""Tell IndexNow search engines (Bing, Yandex, Seznam, Naver, ...) about every URL in the live sitemap.

Run after a publish is live:  python3 tools/indexnow.py
The key file /3270cca7e9ed6df965bbdca2cbdec689.txt at the site root proves ownership; the key is public by design.
"""
import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

HOST = "machinic.reality.design"
KEY = "3270cca7e9ed6df965bbdca2cbdec689"
UA = {"User-Agent": "machinic-reality-inspire-indexnow/1.0"}


def main() -> int:
    with urllib.request.urlopen(urllib.request.Request(f"https://{HOST}/sitemap.xml", headers=UA), timeout=30) as r:
        root = ET.fromstring(r.read())
    urls = [el.text.strip() for el in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc") if el.text]
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, method="POST",
                                 headers={**UA, "Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            status = r.status
    except urllib.error.HTTPError as e:
        status = e.code
    print(f"IndexNow: HTTP {status}, {len(urls)} URL(s) sent")
    return 0 if status in (200, 202) else 1


if __name__ == "__main__":
    sys.exit(main())
