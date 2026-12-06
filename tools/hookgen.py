"""Hook generator + earworm scorer. 2-bar motifs over F#m9 | Dmaj7 (repeated over Aadd9 | E6).
Features drawn from earworm research (common global contour, distinctive local intervals,
repetition) plus dance-pop craft (syncopation, AAAB cells, a signature leap, repeated-note taps)."""
import numpy as np, json, sys
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 11)

SCALE = [54, 56, 57, 59, 61, 62, 64, 66, 68, 69, 71, 73, 74, 76]      # F#3.. E5 in F# minor (A4=69)
CHORD_TONES = [{54, 57, 61, 64, 66, 68, 69, 73, 76}, {62, 66, 69, 73, 74, 76, 57, 61, 64}]   # F#m9, Dmaj7 (pc-ish)
def pc_in(m, b): return (m % 12) in {x % 12 for x in CHORD_TONES[b]}

CELLS = {  # rhythmic cells (onsets in 16ths, lengths in 16ths), each spans `span` 16ths
    'tap-tap-hold': ([0, 1, 2], [1, 1, 2], 4),
    'and-a-one':    ([2, 3], [1, 3], 4),
    'dotted':       ([0, 3], [3, 3], 6),          # 3+3 against 4/4: hemiola pull
    'push':         ([0, 2, 3], [2, 1, 3], 6),
    'stab-gap':     ([1, 2], [1, 2], 4),
}

def build_rhythm(cell):
    on, ln, span = CELLS[cell]
    out = []
    t = 0
    for rep in range(3):                           # A A A
        out += [(t + o, l) for o, l in zip(on, ln)]
        t += span
    # B: the variation fills the rest of 2 bars (32 16ths)
    rest = 32 - t
    k = 0
    while k < rest - 1:
        l = int(rng.choice([1, 2, 2, 3])); l = min(l, rest - k)
        if rng.random() < 0.8: out.append((t + k, l))
        k += l + int(rng.choice([0, 0, 1]))
    return [(o, l) for o, l in out if o < 32]

def gen():
    cell = str(rng.choice(list(CELLS)))
    rh = build_rhythm(cell)
    on, ln, span = CELLS[cell]
    # pitches: cell pitches stated, restated, sequenced; B part free walk
    i = int(rng.integers(3, 10))
    cell_p = []
    for k in range(len(on)):
        cell_p.append(SCALE[i]); i = int(np.clip(i + rng.choice([-1, 0, 0, 1, 2, -2]), 0, len(SCALE) - 1))
    shift = int(rng.choice([0, 0, 1, -1, 2]))       # 3rd statement can be sequenced
    pitches = []
    idx = [SCALE.index(p) for p in cell_p]
    for rep in range(3):
        s = shift if rep == 2 else 0
        pitches += [SCALE[int(np.clip(j + s, 0, len(SCALE) - 1))] for j in idx]
    j = idx[-1]
    while len(pitches) < len(rh):
        j = int(np.clip(j + rng.choice([-2, -1, -1, 0, 1, 1, 2, 4, -3]), 0, len(SCALE) - 1))
        pitches.append(SCALE[j])
    return cell, [(o, l, p) for (o, l), p in zip(rh, pitches)]

def score(notes):
    on = np.array([n[0] for n in notes]); p = np.array([n[2] for n in notes]); ln = np.array([n[1] for n in notes])
    s = 0.0; why = {}
    rng_ = p.max() - p.min(); why['range'] = -abs(rng_ - 8) * 0.4 if rng_ > 4 else -3
    iv = np.diff(p); leaps = np.abs(iv) >= 5
    why['one_leap'] = 2.5 if leaps.sum() == 1 else (0.8 if leaps.sum() == 2 else -2)
    why['stepwise'] = 2.0 * np.mean(np.abs(iv) <= 2)
    why['repeat_note'] = 1.2 if np.any(iv == 0) else -0.5               # the A-A double-tap effect
    synco = np.mean((on % 4) != 0); why['syncopation'] = 3.0 * synco - 0.5 * (synco > 0.85)
    strong = [(o, x) for o, l, x in notes if o % 4 == 0 or l >= 3]
    why['chord_fit'] = 2.0 * np.mean([pc_in(x, 0 if o < 16 else 1) for o, x in strong]) if strong else 0
    k = int(np.argmax(p)); why['arch'] = 1.5 if 0.25 < k / len(p) < 0.75 else 0      # common global contour
    why['density'] = -abs(len(notes) - 9) * 0.3
    why['tension_end'] = 1.0 if p[-1] % 12 in (1, 4, 8) else (-0.5 if p[-1] % 12 == 6 else 0)  # don't resolve: loop pulls
    why['long_note'] = 1.0 if ln.max() >= 3 else -0.5
    s = sum(why.values())
    return s, why

if __name__ == '__main__':
    cands = []
    for _ in range(40000):
        cell, notes = gen(); sc, why = score(notes)
        cands.append((sc, cell, notes, why))
    cands.sort(key=lambda c: -c[0])
    picked, seen_cells = [], set()
    for c in cands:                                  # top 3, all different rhythmic cells
        if c[1] in seen_cells: continue
        picked.append(c); seen_cells.add(c[1])
        if len(picked) == 3: break
    NAMES = {54: 'F#3', 56: 'G#3', 57: 'A3', 59: 'B3', 61: 'C#4', 62: 'D4', 64: 'E4', 66: 'F#4', 68: 'G#4', 69: 'A4',
             71: 'B4', 73: 'C#5', 74: 'D5', 76: 'E5'}
    POS = ['1', '1e', '1&', '1a', '2', '2e', '2&', '2a', '3', '3e', '3&', '3a', '4', '4e', '4&', '4a']
    out = []
    for sc, cell, notes, why in picked:
        txt = ' | '.join(f"b{1 + o // 16} {POS[o % 16]} {NAMES[p]} x{l}" for o, l, p in notes)
        print(f'{sc:5.2f} [{cell}] {txt}')
        out.append({'cell': cell, 'score': sc, 'notes': [(int(o), int(l), int(p)) for o, l, p in notes]})
    json.dump(out, open('/home/claude/band/v5/math_hooks.json', 'w'))
