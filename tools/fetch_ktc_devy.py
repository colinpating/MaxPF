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
    m = re.search(r'var\s+playersArray\s*=\s*(\[.*?\]);\s*\n', r.text, re.S)
    if m:
        data = json.loads(m.group(1))
        json.dump(data, open(os.path.join(out, 'ktc_devy_players.json'), 'w'))
        print('players', len(data), 'fields', sorted(data[0].keys()))
    else:
        names = sorted(set(re.findall(r'var\s+(\w+)\s*=\s*[\[{]', r.text)))
        print('no playersArray; script variables:', names[:40])


if __name__ == '__main__':
    main()
