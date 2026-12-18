"""Use previously unsampled strict SF histories once. Separate cache index."""

from collections import Counter

from collect import block, counts, fmt, key, recall, remember, root
from widen import eligible


def run():
    d = recall("discovery")
    seen = {root(i, d) for i in recall("panel")}
    extra = {}
    for i in sorted(eligible(d), key=key):
        f = root(i, d)
        if f not in seen and fmt(d[i]) == "sf":
            extra.setdefault(f, i)
    print("extra", len(extra), flush=True)
    states = {}
    for f in sorted(extra, key=key):
        i = extra[f]
        states[i] = block(i, d[i])
        remember("extra_states", states)
        print(len(states), Counter(states.values()), counts, flush=True)


if __name__ == "__main__":
    run()
