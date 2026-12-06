# v7 plunder layer: public-domain NASA audio, placed per ChatGPT's spec (specs/plunder_v7.md).
# exec'd by songs/song_v7.py after the v6 arrangement and automation, before the mix.
# Bars in comments are 1-indexed like the spec; code uses 0-indexed bars (bar 57 -> b=56).
import librosa
NASA = '/home/claude/band/samples/nasa'

def clip(name, t0, t1):
    y, _ = librosa.load(f'{NASA}/{name}.mp3', sr=SR, offset=t0, duration=t1 - t0)
    return y / (np.abs(y).max() + 1e-9)

def fade(x, a=0.004, r=0.01):
    x = x.copy(); na, nr = min(int(a * SR), len(x)), min(int(r * SR), len(x))
    x[:na] *= np.linspace(0, 1, na); x[len(x) - nr:] *= np.linspace(1, 0, nr)
    return x

def fit(x, n):
    """loop (with crossfaded seams) or trim x to n samples"""
    if len(x) >= n: return x[:n]
    reps = int(np.ceil(n / len(x)))
    return np.concatenate([fade(x, 0.003, 0.003)] * reps)[:n]

def radio(x): return np.tanh(2.0 * bp(x, 320, 3400, order=3)) * 0.8

def f0_of(x):
    f0, v, _ = librosa.pyin(x, fmin=70, fmax=500, sr=SR, frame_length=2048)
    return float(np.nanmedian(f0[v])) if np.any(v) else 150.0

# ---------- source slices ----------
Q_HI = clip('quindar_1', 2.47, 2.68)      # Quindar intro tone (~2525 Hz)
Q_LO = clip('quindar_1', 2.97, 3.18)      # Quindar outro tone (~2475 Hz)
HOW = [clip('how_do_you_read', a, b) for a, b in ((0.88, 0.97), (0.96, 1.05), (1.04, 1.11), (1.09, 1.23))]
VOWEL = {'read': clip('how_do_you_read', 1.10, 1.21),
         'land': clip('eagle_has_landed', 4.59, 4.70),
         'or': clip('nice_to_be_in_orbit', 4.55, 4.66)}
VF0 = {k: f0_of(v) for k, v in VOWEL.items()}
SATURN = clip('saturn_radio_emissions_1', 2.0, 4.0)
EMF = clip('emfisis_chorus_waves', 1.0, 3.0)
HOUSTON = clip('houston_weve_had_a_problem', 5.70, 7.15)

def beep(x): return fade(x[:int(S16)], 0.002, 0.004)

def hat_hole(b, beat):
    s = int(at(b, beat)); T['hat'][s:s + int(S16)] = 0

def quindar(b, beat, hi):
    hat_hole(b, beat)
    place(T['nasa'], beep(Q_HI if hi else Q_LO), at(b, beat), 0.55)

def vowel_note(word, nm, len16):
    n = int(len16 * S16)
    steps = 12 * np.log2(hz(nm) / VF0[word])
    x = librosa.effects.pitch_shift(fit(VOWEL[word], n + int(0.02 * SR)), sr=SR, n_steps=steps)
    return fade(x[:n], 0.003, 0.012)

def vowel_cell(b, last=('or', 'F#5', 2)):
    for beat, (w, nm, l) in ((1.5, ('read', 'C#5', 1)), (1.75, ('land', 'E5', 1)), (2.5, last)):
        place(T['nasa'], vowel_note(w, nm, l), at(b, beat), 0.8)

def clear(keys, b, b0, b1):
    s, e = int(at(b, b0)), int(at(b, b1))
    for k in keys: T[k][s:e] = 0

def reply(b, full=True):
    """'how do you read?' answering 'where'd you go?' on the downbeat of the drop"""
    clear(('acid', 'hookchop', 'lead'), b, 0, 1.5)        # kick stays; acid + chop lead out until 2&
    pos = (0, 0.25, 0.5, 0.75)
    for i, (p, x) in enumerate(zip(pos, HOW)):
        if i == 3:
            if not full: break                             # bar 85: "how do you-", 1a empty
            x = fit(x, int(1.25 * BEAT)) * np.exp(-np.linspace(0, 3.5, int(1.25 * BEAT)))  # "read" carries through beat 2
        place(T['nasa'], radio(fade(x, 0.003, 0.008)), at(b, p), 1.0)

def swell(src, b, beat0, beat1, duck=None):
    n = int((beat1 - beat0) * BEAT)
    x = bp(fit(src, n), 200, 6000) * np.linspace(0, 1, n) ** 1.5
    if duck is not None:
        d0 = int((duck - beat0) * BEAT); x[d0:] *= 0.2
    place(T['nasa'], fade(x, 0.01, 0.003), at(b, beat0), 4.0)

# ---------- verses: Quindar as percussion (bars 10/12/14/16, then 40/44) ----------
for bar, beat, hi in ((10, 1.5, True), (12, 3.5, False), (14, 1.5, True), (16, 3.5, False), (40, 3.5, False), (44, 3.5, False)):
    quindar(bar - 1, beat, hi)
# ---------- drops: three vowels, one little riff (bars 31, 35, 63) ----------
vowel_cell(30); vowel_cell(34, last=('or', 'A5', 2)); vowel_cell(62)
# ---------- transitions ----------
swell(SATURN, 27, 2.0, 3.25)                    # bar 28: 28 3 -> 28 4e, cut before "go" at 4&
swell(EMF, 55, 2.0, 4.0, duck=3.5)              # bar 56: beats 3-4, ducked under "go", tail dies on the bar line
# ---------- chorus replies (bars 57, 85) ----------
reply(56, full=True); reply(84, full=False)
# ---------- final build: pull the build lead out of Houston's way (bar 76, beats 2-4) ----------
for k in ('hookchop', 'lead'):
    s, e = int(at(75, 1)), int(bs(76)); T[k][s:e] *= 0.15

def post_master(out):
    """added after tape-stop and the bar-93 kill so they stay clean"""
    ref = np.sqrt(np.mean(out[int(bs(72)):int(bs(76))] ** 2))
    h = radio(HOUSTON)[:int(3 * BEAT)]
    h = fade(h, 0.005, 0.03) / (np.sqrt(np.mean(h ** 2)) + 1e-9) * ref * 1.3
    s = int(at(75, 1)); e = min(s + len(h), int(bs(76)))
    out[s:e] += h[:e - s, None]                                    # mono transmission, tail cut before 77
    q = beep(Q_LO); q = q / np.abs(q).max() * 0.35
    s = int(at(92, 3.5)); out[s:s + len(q)] += q[:, None]          # 93 4&: one low Quindar, hard cut
    out[s + len(q):] = 0
    return out
