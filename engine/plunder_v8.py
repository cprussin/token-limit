# v8 plunder layer, agreed with ChatGPT (specs/plunder_v8.md): in the drops NASA *is* the
# bass, the backbeat and the lead; in the verse the archive finishes the singer's sentences;
# in the chorus a low "ro-ger" counter-rhythm. Word timings: specs/nasa_words.json.
# exec'd by songs/song_v8.py after the v6 arrangement, automation and sidechain, before the mix. Bars in comments are 1-indexed.
import librosa, os
NASA = '/home/claude/band/samples/nasa'
for k in ('nasav', 'nasab', 'nasad', 'nasafx', 'nasapad'): T[k] = np.zeros(N)

_raw = {}
def clip(name, t0, t1):
    key = (name, t0, t1)
    if key not in _raw:
        y, _ = librosa.load(f'{NASA}/{name}.mp3', sr=SR, offset=t0, duration=t1 - t0)
        _raw[key] = y / (np.abs(y).max() + 1e-9)
    return _raw[key]

def fade(x, a=0.003, r=0.008):
    x = x.copy(); na, nr = min(int(a * SR), len(x)), min(int(r * SR), len(x))
    x[:na] *= np.linspace(0, 1, na); x[len(x) - nr:] *= np.linspace(1, 0, nr)
    return x

def fit(x, n):
    if len(x) >= n: return x[:n]
    return np.concatenate([fade(x, 0.003, 0.003)] * int(np.ceil(n / len(x))))[:n]

def radio(x, drive=2.0): return np.tanh(drive * bp(x, 320, 3400, order=3)) * 0.8

W = {
    'go': ('quindar_1', 22.00, 22.18), 'read': ('how_do_you_read', 1.10, 1.21),
    'orbit': ('nice_to_be_in_orbit', 4.55, 4.66), 'landed': ('eagle_has_landed', 4.59, 4.70),
    'control': ('computers_are_in_control', 2.10, 2.40),
    'trol': ('computers_are_in_control', 2.22, 2.42), 'ctrol': ('computers_are_in_control', 2.14, 2.42),
    'ea': ('how_do_you_read', 1.13, 1.19), 'clear': ('mercury4_clock_started', 5.10, 5.42),
    'back': ('wheel_stop', 3.14, 3.56), 'ro': ('roger_roll', 0.00, 0.17), 'ger': ('roger_roll', 0.15, 0.40),
    'roger': ('roger_roll', 0.00, 0.40),
    'ignition': ('apollo11_countdown', 0.00, 1.80), 'computers': ('computers_are_in_control', 0.40, 2.45),
    'six': ('apollo11_countdown', 2.86, 3.10), 'five': ('apollo11_countdown', 3.76, 3.98),
    'four': ('apollo11_countdown', 4.30, 4.70), 'three': ('apollo11_countdown', 5.16, 5.60),
    'two': ('quindar_1', 15.94, 16.10), 'one': ('apollo11_countdown', 7.36, 7.80),
    'lift': ('apollo11_countdown', 13.08, 13.26), 'off': ('apollo11_countdown', 13.26, 13.64),
    'systems': ('quindar_1', 18.42, 18.86), 'test': ('quindar_1', 1.76, 1.92),
}
def word(w): return clip(*W[w])

_f0 = {}
def f0_of(w):
    if w not in _f0:
        f0, v, _ = librosa.pyin(word(w), fmin=70, fmax=500, sr=SR, frame_length=2048)
        _f0[w] = float(np.nanmedian(f0[v])) if np.sum(v) >= 3 else 150.0
    return _f0[w]

_pc = {}
def pchop(w, m, len16, tail=0.010):
    """word w pitched to midi m, gated to len16 sixteenths"""
    key = (w, int(m), round(len16, 3), tail)
    if key not in _pc:
        n = int(len16 * S16)
        x = fit(word(w), n + int(0.03 * SR))
        x = librosa.effects.pitch_shift(x, sr=SR, n_steps=12 * np.log2(hz(int(m)) / f0_of(w)))
        _pc[key] = fade(x[:n], 0.002, tail)
    return _pc[key]

def tones(b, lo, hi):
    pcs = {midi(nm) % 12 for nm in CHORDS[chord_at(b)][1]}
    return [m for m in range(lo, hi + 1) if m % 12 in pcs]

def zero(keys, b0, b1, beat0=0, beat1=0):
    s, e = int(at(b0, beat0)), int(at(b1, beat1))
    for k in keys: T[k][s:e] = 0

# ================= 1-8 COLD OPEN: mission collage, the countdown becomes the percussion =================
place(T['nasafx'], radio(word('ignition')), at(1, 0), 0.9)                 # bar 2
place(T['nasafx'], radio(word('computers')), at(3, 0), 0.8)                # bar 4
zero(('hat',), 6, 8)                                                       # bars 7-8: pull the hats
for i, w in enumerate(('six', 'five', 'four', 'three')):
    place(T['nasafx'], radio(fade(word(w)[:int(BEAT)]), 2.6), at(6, i), 1.0)
for i, w in enumerate(('two', 'one')):
    place(T['nasafx'], radio(fade(word(w)[:int(BEAT)]), 2.6), at(7, i), 1.0)
for k in range(3): place(T['nasafx'], radio(fade(word('lift')[:int(S16)], 0.002, 0.006)), at(7, 2 + 0.25 * k), 0.8 + 0.07 * k)
place(T['nasafx'], radio(fade(word('off'))), at(7, 2.75), 1.0)            # "lift-lift-lift-off" into 9

# ================= verses: the archive finishes the singer's sentences =================
# second 4-bar pass of each verse (bars 13-16, 41-44): 4& "read", 4& "clear", empty, then "back"
for b0 in (12, 40):
    place(T['nasav'], pchop('read', 57, 2), at(b0, 3.5), 0.7)
    place(T['nasav'], pchop('clear', 61, 2), at(b0 + 1, 3.5), 0.7)
    zero(('voxc',), b0 + 3, b0 + 3, 3.5, 4.0)                               # the sung "back" goes...
    place(T['nasav'], pchop('back', 54, 2, tail=0.03), at(b0 + 3, 3.5), 0.85)  # ...and NASA says it

# ================= choruses: low "ro-ger" counter-rhythm =================
def roger_cell(b0, nbars=8):
    for rep in range(nbars // 2):
        b = b0 + rep * 2
        lo = tones(b, 59, 66)
        for o, w, m in ((4, 'ro', lo[0]), (5, 'ger', lo[1 % len(lo)]), (12, 'ro', lo[0]), (13, 'ger', lo[1 % len(lo)])):
            place(T['nasav'], pchop(w, m, 1), bs(b) + o * S16, 0.6)
for b0 in (20, 48, 76): roger_cell(b0)

# ================= NASA backbeat (choruses + drops): t/s replace the extra hats, crushed "go" on 4 =================
S_HAT = fade(word('systems')[:int(0.07 * SR)], 0.001, 0.02)
T_HAT = fade(word('test')[:int(0.05 * SR)], 0.001, 0.015)
GO_SN = radio(fade(word('go'), 0.001, 0.02), 3.5)
for b0, nb in ((20, 16), (48, 16), (76, 16)):
    s, e = int(bs(b0)), int(bs(b0 + nb)); T['hat'][s:e] *= 0.35
    for b in range(b0, b0 + nb):
        for beat in range(4): place(T['nasad'], S_HAT if beat % 2 else T_HAT, at(b, beat + 0.75), 0.55)
        place(T['nasad'], GO_SN, at(b, 3), 0.8)

# ================= drops: NASA is the bass, the backbeat and the lead =================
DROPS = ((28, 8), (60, 4), (84, 8))
def nasa_lead(b0, nb):
    for i in range(nb):
        b = b0 + i; pat = CHOP_A if i % 2 == 0 else CHOP_B
        for j, (pos, nm, ln, g) in enumerate(pat):
            if j < 2: x, gg = pchop('go', midi(nm) + 12, 1), (0.55 if j == 0 else 0.85)   # same two "go" slices, accent the 2nd
            else: x, gg = pchop(('read', 'orbit')[j % 2], midi(nm) + 12, max(1, ln)), 0.7 * g
            place(T['nasav'], x, at(b, pos), gg)

def nasa_bass(b0, nb):
    """'control' plays the bassline: the '-trol' tail on most notes, the hard 'tr' only on the
    downbeat of each bar and the octave pops, so it grooves instead of sounding like a drum fill"""
    prev = None
    for (sb, d, m, slide, acc) in sorted(BASS_NOTES):
        if b0 * 4 <= sb < (b0 + nb) * 4:
            pop = prev is not None and m - prev >= 12
            w = 'ctrol' if (sb % 4 == 0 or pop) else 'trol'
            place(T['nasab'], pchop(w, m + 12, max(1, round(d * 4)), tail=0.006), sb * BEAT, 1.0 if acc else 0.8)
        prev = m

for b0, nb in DROPS:
    zero(('hookchop', 'lead', 'bass2'), b0, b0 + nb)                         # the synths step aside
    nasa_lead(b0, nb); nasa_bass(b0, nb)
T['nasab'] = hp(hp(T['nasab'], 125), 125)                                    # mono, off the sine's floor
if os.environ.get('V8_NO_SUB'): zero(('sub',), 28, 36)                       # audition: does the voice alone groove?

# first drop: acid out for bars 29-32, a pitched-down "control" answers the lead in its rests
zero(('acid',), 28, 32)
for b in range(28, 32):
    r = midi(CHORDS[chord_at(b)][0]) + 24
    place(T['nasav'], pchop('control', r, 2), at(b, 2.25), 0.7)
    place(T['nasav'], pchop('control', r + 7, 1), at(b, 3.0), 0.5)

# read / land / or at 31 and 35 only
for b, last in ((30, 'F#5'), (34, 'A5')):
    for beat, (w, nm, l) in ((1.5, ('read', 'C#5', 1)), (1.75, ('landed', 'E5', 1)), (2.5, ('orbit', last, 2))):
        place(T['nasav'], pchop(w, midi(nm), l), at(b, beat), 0.75)

# half-time drop 57-60: "how do you read?" starts it, then the same "read" vowel *is* the wide gated chords
HOW = [clip('how_do_you_read', a, b) for a, b in ((0.88, 0.97), (0.96, 1.05), (1.04, 1.11), (1.09, 1.23))]
def reply(b, full=True):
    zero(('acid', 'hookchop', 'lead', 'nasav'), b, b, 0, 1.5)
    for i, (p, x) in enumerate(zip((0, 0.25, 0.5, 0.75), HOW)):
        if i == 3:
            if not full: break
            x = fit(x, int(1.25 * BEAT)) * np.exp(-np.linspace(0, 3.5, int(1.25 * BEAT)))
        place(T['nasafx'], radio(fade(x, 0.003, 0.008)), at(b, p), 1.0)
reply(56, True); reply(84, False)
zero(('fb', 'chop'), 56, 60)
gate = (np.arange(int(BAR) + 1) % int(S16) < int(S16 * 0.6)).astype(float)
gate = np.convolve(gate, np.ones(64) / 64, 'same')
for b in range(56, 60):
    ch = CHORDS[chord_at(b)][1]
    start = at(b, 1.5) if b == 56 else bs(b)                                # bar 57 waits for "read" to land
    for j, nm in enumerate(ch[:4]):
        x = pchop('ea', midi(nm) + 12, 16, tail=0.05) * gate[:int(16 * S16)]   # vowel only: the word turns into the chord
        place(T['nasapad'], x[:int(bs(b + 1) - start)], start, 0.45)
    for nm, beat in (('C#6', 1.0), ('A5', 1.5), ('E6', 3.0), ('C#6', 3.5)):
        if b == 56 and beat < 1.5: continue
        place(T['nasav'], pchop('ea', midi(nm) - 12, 2), at(b, beat), 0.6)

# ================= bridge 65-72: one source, "orbit", stretched =================
def grain_pad(w, m, n, seed=0):
    src = pchop(w, m, 2)
    r = np.random.default_rng(seed); g = int(0.07 * SR); hop = int(0.018 * SR)
    out = np.zeros(n + g); win = np.hanning(g)
    for s in range(0, n, hop):
        o = r.integers(0, max(1, len(src) - g)); out[s:s + g] += src[o:o + g] * win
    return lp(out[:n], 2500)
for b in range(64, 70):
    l0 = 1.0 if b < 68 else (1.0 if b == 68 else 0.5); l1 = 1.0 if b < 68 else (0.5 if b == 68 else 0.0)
    for j, nm in enumerate(CHORDS[chord_at(b)][1][:3]):                     # full 65-68, fades 69-70, gone by "mine"
        x = grain_pad('orbit', midi(nm), int(BAR), seed=b * 3 + j) * np.linspace(l0, l1, int(BAR))
        place(T['nasapad'], fade(x, 0.01, 0.01), bs(b), 0.3)

# ================= transitions (v7) =================
SATURN = clip('saturn_radio_emissions_1', 2.0, 4.0)
EMF = clip('emfisis_chorus_waves', 1.0, 3.0)
def swell(src, b, beat0, beat1, duck=None, g=4.0):
    n = int((beat1 - beat0) * BEAT)
    x = bp(fit(src, n), 200, 6000) * np.linspace(0, 1, n) ** 1.5
    if duck is not None: x[int((duck - beat0) * BEAT):] *= 0.2
    place(T['nasafx'], fade(x, 0.01, 0.003), at(b, beat0), g)
swell(SATURN, 27, 2.0, 3.25); swell(EMF, 55, 2.0, 4.0, duck=3.5)

# ================= final build: pull the build lead out of Houston's way =================
for k in ('hookchop', 'lead'):
    s, e = int(at(75, 1)), int(bs(76)); T[k][s:e] *= 0.15

HOUSTON = clip('houston_weve_had_a_problem', 5.70, 7.15)
def post_master(out):
    ref = np.sqrt(np.mean(out[int(bs(72)):int(bs(76))] ** 2))
    h = radio(HOUSTON)[:int(3 * BEAT)]
    h = fade(h, 0.005, 0.03) / (np.sqrt(np.mean(h ** 2)) + 1e-9) * ref * 1.3
    s = int(at(75, 1)); e = min(s + len(h), int(bs(76)))
    room = 0.95 - np.abs(out[s:e]).max()                                   # don't let the transmission set the master peak
    h *= min(1.0, max(room, 0.2) / (np.abs(h).max() + 1e-9) * 1.6)
    h = np.tanh(h / 0.9) * 0.9
    out[s:e] += h[:e - s, None]
    # 93 4&: the dry "Roger" from the chorus take, fit into the last two sixteenths, hard cut
    r = word('roger'); r = librosa.effects.time_stretch(r, rate=len(r) / (2 * S16))[:int(2 * S16)]
    r = fade(r, 0.002, 0.002) / np.abs(r).max() * 0.5
    s = int(at(92, 3.5)); e = min(len(out), s + len(r)); out[s:e] += r[:e - s, None]; out[e:] = 0
    return out
