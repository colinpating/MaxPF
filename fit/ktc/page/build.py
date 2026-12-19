"""Builds index.html from template.html and the roster values (fit/ktc/roster_titles.py output).

usage: python3 build.py <roster_titles.json> <out.html>
"""
import json
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(sys.argv[1]))
blob = json.dumps(data, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
html = open(os.path.join(here, 'template.html'), encoding='utf-8').read()
for marker, filename in [('/*OFFICE_CSS*/', 'office.css'), ('/*OFFICE_JS*/', 'office.js')]:
    assert html.count(marker) == 1
    with open(os.path.join(here, filename), encoding='utf-8') as asset:
        html = html.replace(marker, asset.read())
core = open(os.path.join(here, 'lineup.cjs'), encoding='utf-8').read().split('// Node exports')[0]
html = html.replace('/*LINEUP*/', core)
assert html.count('/*DATA*/') == 1
open(sys.argv[2], 'w', encoding='utf-8').write(html.replace('/*DATA*/', blob))
print('wrote', sys.argv[2], len(html) + len(blob), 'bytes')
