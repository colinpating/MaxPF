"""Single-year aging state and career price. Keep this module identical in both exporters."""

import numpy as np
from scipy.special import expit

BASIS = "career-adjacent-2025"
KNOTS = (24, 27, 30, 33, 36)

# Active by games and points per game relative to replacement. One year away
# can return. The remaining probability is in an absorbing state, worth zero.
GAMES = np.array([1.0, 5.0, 10.0, 14.0, 17.0])
MARG = np.array([-11.0, -5.0, -1.0, 0.25, 2.0, 5.0, 8.0, 12.0, 17.0, 24.0])
G = np.repeat(GAMES, len(MARG))
M = np.tile(MARG, len(GAMES))
ACTIVE = len(G)
VALUE = np.r_[G * M.clip(min=0), 0.0, 0.0]
N = len(VALUE)
MC = np.arange(18, 56)
RULES = {"sf": "100", "1qb": "50"}


def split(grid, x):
    i = np.searchsorted(grid, x).clip(1, len(grid) - 1)
    w = ((x - grid[i - 1]) / (grid[i] - grid[i - 1])).clip(0, 1)
    return i - 1, 1 - w, i, w


def sprinkle(dst, p, g, m):
    """Bilinear assignment preserves expected games and positive margin."""
    lo, l, hi, h = split(GAMES, g)
    j, a, k, b = split(MARG, m)
    rows = np.arange(len(dst))
    for x, r in [(lo, l), (hi, h)]:
        for y, s in [(j, a), (k, b)]:
            dst[rows, x * len(MARG) + y] += p * r * s


def state(play, games, share, margin, lv, typ):
    v = np.zeros((len(play), N))
    sprinkle(v, play * share, games, np.clip(margin, 0.25, 24))
    # Two kinds of sub-replacement player. Keep the negative margin below zero.
    below = np.clip(typ - lv - 1, -10, -1.0)
    sprinkle(v, play * (1 - share), games, below * np.ones(len(play)))
    return v


def design(g, m, age, lv, typ):
    # One annual step. At year five there is no observed draft or recent-trend update.
    shrunk = ((m + lv - typ) * g / (g + 4) / 5).clip(-2.5, 2)
    return np.column_stack(
        [
            np.ones(len(g)),
            shrunk,
            shrunk.clip(min=0),
            (shrunk - 1).clip(min=0),
            g / 14,
            (g == 0) * 1.0,
            ((g == 0) & (m > 0)) * 1.0,
            np.log1p(g) / 3,
        ]
        + [(age + 1 - k).clip(min=0) / 4 for k in KNOTS]
    )


class Fitted:
    """Serializable transition coefficients for one format and position."""

    def __init__(self, params):
        self.lv = params["lv"]
        self.typ = params["typ"]
        self.cap = params["cap"]
        self.co = np.asarray(params["co"])
        self.scale = params["scale"]
        self.rgames = params["rgames"]
        self.base_share = params["base_share"]
        self.active_mean = params["active_mean"]

    def transitions(self, shift, returning):
        g = np.tile(np.r_[G, 0.0, 0.0], len(MC))
        m = np.tile(np.r_[M, -1.0, 1.0], len(MC))
        x = design(g, m, np.repeat(MC, N), self.lv, self.typ)
        play = expit(x @ self.co[0] + shift)
        games, hit, margin = [expit(x @ c) for c in self.co[1:]]
        p = state(play, 1 + 16 * games, hit, margin * self.cap, self.lv, self.typ)
        if returning:
            p[np.arange(len(g)), ACTIVE + (m > 0).astype(int)] = (1 - play) * (g > 0)
        assert (p.sum(1) <= 1 + 1e-10).all()
        return p.reshape(len(MC), N, N)

    def initial(self, d, method):
        if "survival" in d and method == "direct":
            p = state(
                d.survival.to_numpy(),
                d.games_if_active.to_numpy(),
                d.hit.to_numpy(),
                d.margin.to_numpy(),
                self.lv,
                self.typ,
            )
        else:
            # Reconstruct a mixture with E[PAR] equal to the fifth forecast.
            # High means imply both a better chance of surviving and more per start.
            y = d.par.to_numpy().clip(min=0)
            active_above = np.minimum(0.98, y / self.scale)
            extra = np.sqrt(active_above) * (1 - self.base_share)
            if method == "sparse":
                extra = active_above * (1 - self.base_share)
            play = np.minimum(1, active_above + extra)
            p = np.zeros((len(y), N))
            sprinkle(
                p,
                active_above,
                np.full(len(y), self.rgames),
                np.clip(y / np.maximum(1e-10, active_above) / self.rgames, 0.25, 24),
            )
            sprinkle(
                p,
                play - active_above,
                np.full(len(y), self.active_mean),
                np.full(len(y), np.clip(self.typ - self.lv - 1, -10, -1.0)),
            )
        np.testing.assert_allclose(p @ VALUE, d.par, atol=1e-7)
        return p


def roll(p, age, t):
    """Time step starts at year five. The first returned expectation is for year six."""
    active = []
    par = []
    for step in range(5):
        yr = (age + step - MC[0]).clip(0, len(MC) - 1).astype(int)
        new = np.zeros_like(p)
        for j in np.unique(yr):
            use = yr == j
            new[use] = p[use] @ t[j]
        p = new
        par.append(p @ VALUE)
        active.append(p[:, :ACTIVE].sum(1))
    return np.column_stack(par), np.column_stack(active)


AGES = np.arange(16, 60)


def future_par(t):
    """PAR for each starting age, state and tail season. Multiply backward from the reward."""
    year = (AGES[:, None] + 4 + np.arange(5) - MC[0]).clip(0, len(MC) - 1)
    out = np.empty((len(AGES), N, 5))
    for h in range(5):
        v = np.broadcast_to(VALUE, (len(AGES), N))
        for j in range(h, -1, -1):
            v = np.einsum("ijk,ik->ij", t[year[:, j]], v)
        out[:, :, h] = v
    return out


def bounded(profile, ages, cap=0.05):
    """Largest non-increasing curve below fitted prices with at most cap annual decline."""
    v = np.minimum.accumulate(np.log(profile), axis=1)
    slope = np.log1p(-cap) * np.arange(len(AGES))
    v = np.minimum.accumulate((v - slope)[:, ::-1], axis=1)[:, ::-1] + slope
    i = (np.asarray(ages) - AGES[0]).clip(0, len(AGES) - 1)
    a = i.astype(int).clip(max=len(AGES) - 2)
    r = np.arange(len(i))
    return np.exp(v[r, a] * (a + 1 - i) + v[r, a + 1] * (i - a))


def extend(frame, config, smooth=True):
    """Return the career factor and the calibrated tail before smoothing or normalization."""
    if config["version"] != BASIS:
        raise ValueError("Rebuild matching career tables before exporting prices")
    frame = frame.reset_index(drop=True)
    tail = np.zeros((len(frame), len(AGES)))
    for pos, d in frame.groupby("pos"):
        m = Fitted(config["positions"][pos])
        initial = m.initial(d, "direct")
        t = m.transitions(*config["survival"])
        par = np.einsum("ij,ajh->iah", initial, future_par(t))
        v = par * d.k.values[:, None, None]
        v *= 1 + d.beta.values[:, None, None] * np.maximum(0, 1 - v / 2)
        tail[d.index] = v @ (1.08 ** -np.arange(5, 10))
    excess = config["excess"]
    if "excess" in frame:
        excess = frame.excess.to_numpy()[:, None]
    tail *= excess / config["reference"]
    base = frame.live.to_numpy()[:, None]
    target = (base + tail) / (1 + excess)
    quote = base + config["weight"] * (target - base)
    if not np.isfinite(quote).all() or (quote < 0).any():
        raise ValueError("Invalid career projection")
    rates = np.divide(quote, base, where=base > 0, out=np.ones_like(quote))
    age = frame.age.to_numpy()
    if not np.isfinite(age).all():
        raise ValueError("Missing age at first forecast season")
    idx = np.arange(len(frame)), (age.astype(int) - AGES[0]).clip(0, len(AGES) - 1)
    return (bounded(rates, age) if smooth else rates[idx]), tail[idx]
