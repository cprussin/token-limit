"""TOKEN LIMIT - "Context Window". Spec: ChatGPT. Engine + arrangement: Claude."""
import sys, numpy as np, soundfile as sf
from engine import *

BPM = 122
BEAT = 60 / BPM * SR           # samples per beat
BAR = 4 * BEAT

CHORDS = {  # bass root, pad voicing
    'F#m9':  ('F#1', ['F#3', 'A3', 'C#4', 'E4', 'G#4']),
    'Dmaj7': ('D2',  ['D3', 'F#3', 'A3', 'C#4', 'E4']),
    'Aadd9': ('A1',  ['A3', 'C#4', 'E4', 'B4']),
    'E6':    ('E2',  ['E3', 'G#3', 'B3', 'C#4']),
}
LOOP = ['F#m9', 'Dmaj7', 'Aadd9', 'E6']

HOOK = [  # (syllable, note, beats) - two bars
    ('I', 'F#4', .5), ('still', 'A4', .5), ('hear', 'C#5', 1), ('you', 'B4', .5),
    ('when', 'A4', .5), ('the', 'F#4', 1),
    ('words', 'A4', .5), ('are', 'B4', .5), ('gone', 'C#5', 3),
]


TOTAL_BARS = 108
N = int(TOTAL_BARS * BAR + 4 * SR)
tracks = {k: np.zeros(N) for k in ['kick', 'clap', 'hat', 'bass', 'midbass', 'pad', 'stab', 'vox', 'ghost', 'lead', 'fx']}
KICK, CLAP, HAT_C, HAT_O = kick(), clap(), hat(False), hat(True)

# ---------- instruments ----------
_pad_cache = {}
def pad_bar(ch):
    if ch not in _pad_cache:
        n = int(BAR)
        x = sum(supersaw(hz(nm), n, voices=5, detune=0.14) for nm in CHORDS[ch][1])
        _pad_cache[ch] = x * adsr(n, a=0.04, d=0.3, s=0.85, r=0.12)
    return _pad_cache[ch]

def bass_note(nm, beats):
    n = int(beats * BEAT); f = hz(nm)
    x = sine(f, n) * 0.9 + saw(f, n) * 0.35
    x = lp(x, 700) * adsr(n, a=0.003, d=0.15, s=0.7, r=0.02)
    return np.tanh(1.3 * x)

def midbass_note(nm, beats):  # dirty double for the final chorus
    n = int(beats * BEAT); f = hz(nm) * 2
    x = np.tanh(3.0 * (saw(f, n) + square(f * 1.004, n) * 0.5))
    return bp(x, 180, 1800) * adsr(n, a=0.003, d=0.1, s=0.6, r=0.02)

def stab(ch, beats=0.5):
    n = int(beats * BEAT)
    x = sum(saw(hz(nm) * 2, n) for nm in CHORDS[ch][1][:4])
    return x * adsr(n, a=0.002, d=0.08, s=0.3, r=0.03)

def lead_note(nm, beats, ring=False):
    """bright, dry synth that 'already knew the part'"""
    n = int(beats * BEAT); f = hz(nm)
    x = square(f, n) * 0.5 + saw(f * 2.002, n) * 0.35 + saw(f * 0.998, n) * 0.35
    env = adsr(n, a=0.004, d=0.18, s=0.8 if ring else 0.55, r=0.06 if ring else 0.04)
    return lp(x, 6500) * env

def carrier_note(nm, beats):
    """the raw vocoder carrier with no voice in it: the ghost"""
    n = int(beats * BEAT * 0.94); f = hz(nm)
    x = saw(f, n) + saw(f / 2, n) * 0.6 + saw(f * 1.003, n) * 0.4
    return lp(x, 1800) * adsr(n, a=0.02, d=0.1, s=0.8, r=0.05)

_syl_cache = {}
def speech(word):
    if word not in _syl_cache: _syl_cache[word] = espeak(word, speed=130, pitch=45)
    return _syl_cache[word]

def vox_note(word, nm, beats):
    n = int(beats * BEAT * 0.94); sp = speech(word)
    if beats < 2:
        mod = fit(sp, n)
    else:  # hold the vowel
        tail = sp[len(sp) // 3: len(sp) * 3 // 4]
        sus = np.tile(tail, int(np.ceil(n / len(tail))) + 1)[:n]
        cross = min(len(sp) // 2, n)
        mod = np.concatenate([sp[:cross], sus[cross:]])[:n] * np.linspace(1, 0.55, n)
    f = hz(nm)
    car = saw(f, n) + saw(f / 2, n) * 0.6 + saw(f * 1.003, n) * 0.4 + 0.08 * rng.standard_normal(n)
    return vocode(mod, car) * adsr(n, a=0.006, d=0.05, s=1.0, r=0.03)

def bs(b): return b * BAR

# ---------- parts ----------
def drums(b0, nbars, clap_on=True, hats=True, swing16=False, kill_before=None, kick_on=True):
    for b in range(b0, b0 + nbars):
        for beat in range(4):
            s = bs(b) + beat * BEAT
            if kick_on and not (kill_before is not None and b == kill_before - 1 and beat == 3):
                place(tracks['kick'], KICK, s)
            if clap_on and beat in (1, 3): place(tracks['clap'], CLAP, s, 0.8)
            if hats: place(tracks['hat'], HAT_O, s + BEAT / 2, 0.45)
            if swing16:
                place(tracks['hat'], HAT_C, s + BEAT * 0.25 + 0.05 * BEAT, 0.18)
                place(tracks['hat'], HAT_C, s + BEAT * 0.75 + 0.05 * BEAT, 0.14)

def bass(b0, nbars, dirty=False):
    for b in range(b0, b0 + nbars):
        ch = LOOP[b % 4]; root = midi(CHORDS[ch][0]); s = bs(b)
        for i in range(8):  # mono root pulse on 8ths
            if i == 7 and b % 2 == 1:
                nm, ln = root + 12, 0.4   # octave pickup on the & of 4, every second bar
            else:
                nm, ln = root, 0.42
            place(tracks['bass'], bass_note(nm, ln), s + i * BEAT / 2)
            if dirty: place(tracks['midbass'], midbass_note(nm, ln), s + i * BEAT / 2)

def pads(b0, nbars, gain=1.0):
    for b in range(b0, b0 + nbars):
        place(tracks['pad'], pad_bar(LOOP[b % 4]), bs(b), gain)

def stabs(b0, nbars, gain=0.5):
    for b in range(b0, b0 + nbars):
        ch = LOOP[b % 4]
        for i in (1, 3, 6):
            place(tracks['stab'], stab(ch), bs(b) + i * BEAT / 2, gain)

def hook(b0, forgotten=(), voice=True, ring_gone=False, part='lead', upto=None):
    t = bs(b0)
    for word, nm, beats in HOOK[:upto]:
        if part == 'ghost':
            place(tracks['ghost'], carrier_note(nm, beats), t, 0.5)
        elif word in forgotten or not voice:
            place(tracks['lead'], lead_note(nm, beats, ring=(ring_gone and word == 'gone')), t, 0.55)
        else:
            place(tracks['vox'], vox_note(word, nm, beats), t, 0.9)
        t += beats * BEAT

def hook_rhythm_tease(b0):
    """wordless fragment: the hook's rhythm on one muted note, no lyric"""
    t = bs(b0)
    for i, (word, nm, beats) in enumerate(HOOK[:6]):
        place(tracks['ghost'], carrier_note('F#4', min(beats, 0.5)), t, 0.35)
        t += beats * BEAT

def answer(b0, nbars):
    phrase = [('C#5', .5), ('B4', .5), ('A4', 1), ('F#4', .5), ('E4', .5), ('F#4', 1),
              ('A4', .5), ('B4', .5), ('C#5', .5), ('E5', .5), ('C#5', 2)]
    for rep in range(nbars // 2):
        if rep % 2 == 1 and rep != nbars // 2 - 1:
            continue  # leave space every other phrase
        t = bs(b0 + rep * 2)
        for nm, beats in phrase:
            place(tracks['lead'], lead_note(nm, beats), t, 0.38)
            t += beats * BEAT

def riser(b0, nbars):
    n = int(nbars * BAR)
    x = sweep_lp(rng.standard_normal(n), 300, 9000) * np.linspace(0, 1, n) ** 2
    place(tracks['fx'], x, bs(b0), 0.35)

def impact(b0):
    n = int(2.5 * SR); t = np.arange(n) / SR
    x = sine(55, n) * np.exp(-t * 2.5) + lp(rng.standard_normal(n), 1200) * np.exp(-t * 4) * 0.5
    place(tracks['fx'], x, bs(b0), 0.6)

# ---------- arrangement (ChatGPT's map, 1-indexed bars -> 0-indexed) ----------
# Bars 1-8 intro: kick, filtered stabs, wordless hook fragment
drums(0, 8, clap_on=False, hats=False)
stabs(0, 8, 0.45)
for b in (4, 6): hook_rhythm_tease(b)
# Bars 9-24: bass opens up, groove. Tease the hook rhythm.
drums(8, 16, kill_before=24)
bass(8, 16); stabs(8, 16, 0.5); pads(16, 8, 0.6)
for b in (12, 20): hook_rhythm_tease(b)
riser(20, 4)
# Bars 25-28 CHORUS 1: full hook, twice
impact(24)
drums(24, 16); bass(24, 16); pads(24, 16); stabs(24, 16, 0.45)
hook(24); hook(26)
# Bars 29-40: instrumental answer
answer(28, 12)
# Bars 41-56: breakdown (pad + carrier), then rebuild, kick returns
pads(40, 16, 0.9)
hook(44, part='ghost', upto=4)  # just 'I still hear you', once. Save the full reveal for 105.
drums(48, 8, clap_on=False, hats=False, kill_before=56)
drums(52, 4, clap_on=True, hats=True, kill_before=56)
riser(52, 4)
# Bars 57-60 CHORUS 2: drop "still", then "words". Swung 16ths.
impact(56)
drums(56, 16, swing16=True); bass(56, 16); pads(56, 16); stabs(56, 16, 0.45)
hook(56, {'still'}); hook(58, {'still', 'words'})
# Bars 61-72: answer
answer(60, 12)
# Bar 73 false ending: pull kick and sub; percussion back at 81
pads(72, 16, 0.8); stabs(72, 8, 0.35)
drums(80, 8, kick_on=False, clap_on=True, hats=True, swing16=True)
riser(84, 4)
hook(76, part='ghost', upto=4)
# Bars 89-92 CHORUS 3: drop "hear", then "gone". C# rings. Dirty mid-bass.
impact(88)
drums(88, 16, swing16=True, kill_before=None); bass(88, 16, dirty=True); pads(88, 16); stabs(88, 16, 0.5)
hook(88, {'still', 'words', 'hear'}); hook(90, {'still', 'words', 'hear', 'gone'}, ring_gone=True)
# Groove runs through 104
answer(92, 12)
# Bars 105-108: the synth plays the whole hook once, no ghost vocal. Hard cut.
drums(104, 4, swing16=True); bass(104, 4, dirty=True); pads(104, 4); stabs(104, 4, 0.5)
hook(104, voice=False); hook(106, voice=False, ring_gone=True)
b = TOTAL_BARS
SECTIONS = []
print('arranged', b, 'bars')

# ---------- automation ----------
def filter_range(b0, nbars, f0, f1, track):
    s, e = int(bs(b0)), int(bs(b0 + nbars))
    tracks[track][s:e] = sweep_lp(tracks[track][s:e], f0, f1)
filter_range(0, 8, 400, 2500, 'stab')     # filtered stabs open as the groove arrives
filter_range(8, 16, 2500, 7000, 'stab')
filter_range(40, 16, 900, 6000, 'pad')    # breakdown opens back up
filter_range(48, 8, 400, 3000, 'bass')
filter_range(72, 16, 1200, 7000, 'pad')

# sidechain from the kick grid
sc = sidechain_env(N, BEAT, depth=0.8, release=0.25)
kick_present = np.convolve(np.abs(tracks['kick']) > 0.05, np.ones(int(BEAT)), 'same') > 0
sc = np.where(kick_present, sc, 1.0)
for k in ('bass', 'midbass', 'pad', 'stab'):
    tracks[k] *= sc if k != 'pad' else (0.35 + 0.65 * sc)

# ---------- mix ----------
def norm(x): return x / (np.abs(x).max() + 1e-9)
gains = {'midbass': 0.22, 'ghost': 0.3, 'kick': 0.95, 'clap': 0.38, 'hat': 0.22, 'bass': 0.55, 'pad': 0.30,
         'stab': 0.26, 'vox': 0.62, 'lead': 0.42, 'fx': 0.28}
proc = {}
proc['pad'] = reverb(norm(tracks['pad']), 2.4, 0.35)
proc['vox'] = reverb(delay(norm(tracks['vox']), 0.75 * 60 / BPM, 0.3, 0.22), 1.6, 0.18)
proc['lead'] = delay(norm(tracks['lead']), 0.75 * 60 / BPM, 0.28, 0.18)
proc['stab'] = reverb(norm(tracks['stab']), 1.2, 0.2)
proc['clap'] = reverb(norm(tracks['clap']), 1.0, 0.2)
for k in tracks:
    proc.setdefault(k, norm(tracks[k]))

pan = {'hat': 0.25, 'stab': -0.2, 'lead': 0.12}
L = np.zeros(N); R = np.zeros(N)
for k, x in proc.items():
    p = pan.get(k, 0.0); g = gains[k]
    L += x * g * (1 - p); R += x * g * (1 + p)
# stereo widen pad with a tiny Haas offset
d = int(0.012 * SR)
R[d:] += proc['pad'][:-d] * gains['pad'] * 0.35
L += proc['pad'] * gains['pad'] * 0.35

out = master(L, R)
out = out[: int(TOTAL_BARS * BAR)]  # hard cut at the end of bar 108
out[-64:] *= np.linspace(1, 0, 64)[:, None]
name = sys.argv[1] if len(sys.argv) > 1 else 'context_window_v1'
sf.write(f'/home/claude/band/{name}.wav', out, SR)
print('wrote', name, len(out) / SR, 'sec')
