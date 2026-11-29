"""Save KeepTradeCut's devy rankings page (crowdsourced dynasty values for college prospects) for inspection:
the raw HTML and, if found, the embedded player list as JSON.

usage: python3 -I tools/fetch_ktc_devy.py <out_dir>
"""
import json
import os
import re
import sys

import requests

URL = 'https://keeptradecut.com/devy-rankings'


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    r = requests.get(URL, timeout=60, headers={'User-Agent': 'Mozilla/5.0 (MaxPF rookie board)'})
    print('status', r.status_code, 'bytes', len(r.content))
    open(os.path.join(out, 'ktc_devy.html'), 'w').write(r.text)
    # the full player list lives in a script the page loads first (/early/dataCache.js)
    m = re.search(r'src="(/early/dataCache\.js[^"]*)"', r.text)
    if m:
        c = requests.get('https://keeptradecut.com' + m.group(1), timeout=60, headers={'User-Agent': 'Mozilla/5.0 (MaxPF rookie board)'})
        print('dataCache status', c.status_code, 'bytes', len(c.content))
        open(os.path.join(out, 'ktc_dataCache.js'), 'w').write(c.text)
    m = re.search(r'src="(/js/site\.min\.js[^"]*)"', r.text)
    if m:
        c = requests.get('https://keeptradecut.com' + m.group(1), timeout=60, headers={'User-Agent': 'Mozilla/5.0 (MaxPF rookie board)'})
        open(os.path.join(out, 'ktc_site.min.js'), 'w').write(c.text)
        for k in sorted(set(re.findall(r'.{0,160}playersVersion.{0,160}', c.text)))[:6]:
            print('playersVersion use:', k)
    # report every script variable with its size, and keep the biggest JSON-looking one
    found = []
    for m in re.finditer(r'var\s+(\w+)\s*=\s*', r.text):
        start = m.end()
        if r.text[start:start + 1] not in '[{':
            continue
        try:
            obj, end = json.JSONDecoder().raw_decode(r.text[start:])
        except ValueError:
            continue
        found.append((m.group(1), len(json.dumps(obj)), obj))
    for name, size, _ in found:
        print('var', name, size)
    if found:
        name, size, obj = max(found, key=lambda x: x[1])
        json.dump(obj, open(os.path.join(out, f'ktc_devy_{name}.json'), 'w'))
        print('saved', name)

if __name__ == '__main__':
    main()
