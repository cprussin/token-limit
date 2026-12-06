"""TOKEN LIMIT - "Context Window" v3.
Song/structure: ChatGPT. Engine/production: Claude. Map agreed between both, bars 1-indexed in comments."""
import sys, numpy as np, soundfile as sf
from engine import *

BPM = 122
BEAT = 60 / BPM * SR
BAR = 4 * BEAT
S16 = BEAT / 4
TOTAL = 88
N = int(TOTAL * BAR + 4 * SR)

CHORDS = {
    'F#m9':  ('F#1', ['F#3', 'A3', 'C#4', 'E4', 'G#4']),
    'Dmaj7': ('D2',  ['D3', 'F#3', 'A3', 'C#4', 'E4']),
    'Aadd9': ('A1',  ['A3', 'C#4', 'E4', 'B4']),
    'E6':    ('E2',  ['E3', 'G#3', 'B3', 'C#4']),
}
LOOP = ['F#m9', 'Dmaj7', 'Aadd9', 'E6']
def chord_at(b): return LOOP[b % 4]

HOOK = [('I', 'F#4', .5), ('still', 'A4', .5), ('hear', 'C#5', 1), ('you', 'B4', .5),
        ('when', 'A4', .5), ('the', 'F#4', 1), ('words', 'A4', .5), ('are', 'B4', .5), ('gone', 'C#5', 3)]
ALL = {w for w, _, _ in HOOK}

T = {k: np.zeros(N) for k in ['kick', 'snare', 'clap', 'hat', 'tom', 'sub', 'quack', 'midbass', 'pad',
                              'stab', 'fb', 'riff', 'vox', 'chop', 'ghost', 'lead', 'brass', 'fx']}
def bs(b): return b * BAR          # b is 0-indexed bar
def at(b, beat): return bs(b) + beat * BEAT

KICK, CLAP, HAT_C, HAT_O = kick(), clap(), hat(False), hat(True)
def snare():
    n = int(0.35 * SR); t = np.arange(n) / SR
    body = sine(190, n) * np.exp(-t * 25) * 0.7
    nz = bp(rng.standard_normal(n), 1500, 9000) * np.exp(-t * 16)
    return np.tanh(1.5 * (body + nz))
SNARE = snare()
def tom(f=70, n=int(0.6 * SR)):
    t = np.arange(n) / SR
    fr = f * (1 + 1.2 * np.exp(-t * 30))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 5)

# ================= instruments =================
_cache = {}
def memo(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def pad_bar(ch):
    def mk():
        n = int(BAR)
        x = sum(supersaw(hz(nm), n, voices=5, detune=0.12) for nm in CHORDS[ch][1])
        x = lp(x, 3800) * adsr(n, a=0.05, d=0.3, s=0.85, r=0.12)
        return x
    return memo(('pad', ch), mk)

def sub_note(nm, beats):
    return memo(('sub', nm, beats), lambda: (lambda n: sine(hz(nm), n) * adsr(n, 0.003, 0.1, 0.85, 0.02))(int(beats * BEAT)))

def quack_note(nm, beats):
    """Daft Punk resonant saw: short filter envelope, high Q -> quack"""
    def mk():
        n = int(beats * BEAT); f = hz(nm) * 2
        x = saw(f, n) + 0.5 * saw(f * 1.005, n)
        out = np.zeros(n); blk = 128; zi = None
        for i in range(0, n, blk):
            t = i / SR
            fc = 350 + 3200 * np.exp(-t * 22)
            b_, a_ = signal.iirpeak(min(fc, 8000) / (SR / 2), 4.5)
            lpb, lpa = signal.butter(2, min(fc * 1.2, 9000) / (SR / 2))
            seg = x[i:i + blk]
            out[i:i + len(seg)] = signal.lfilter(lpb, lpa, seg) + 0.6 * signal.lfilter(b_, a_, seg)
        return np.tanh(1.8 * out) * adsr(n, 0.002, 0.12, 0.35, 0.02)
    return memo(('quack', nm, beats), mk)

def midbass_note(nm, beats):
    def mk():
        n = int(beats * BEAT); f = hz(nm) * 2
        x = np.tanh(3.0 * (saw(f, n) + square(f * 1.004, n) * 0.5))
        return bp(x, 180, 1800) * adsr(n, 0.003, 0.1, 0.6, 0.02)
    return memo(('mid', nm, beats), mk)

def stab(ch, beats=0.5):
    def mk():
        n = int(beats * BEAT)
        x = sum(saw(hz(nm) * 2, n) for nm in CHORDS[ch][1][:4])
        return x * adsr(n, 0.002, 0.08, 0.3, 0.03)
    return memo(('stab', ch, beats), mk)

def lead_note(nm, beats, ring=False):
    """ChatGPT's spec: centered pulse + two saws at +/-8 cents, 90ms filter env 4k->1.5k,
    octave-up triangle swelling in after 100ms on notes longer than a beat."""
    def mk():
        n = int(beats * BEAT); f = hz(nm)
        c = 2 ** (8 / 1200)
        x = square(f, n) * 0.55 + saw(f * c, n) * 0.4 + saw(f / c, n) * 0.4
        t = np.arange(n) / SR
        out = np.zeros(n); blk = 128
        for i in range(0, n, blk):
            fc = 1500 + 2500 * np.exp(-(i / SR) / 0.09)
            bb, aa = signal.butter(2, fc / (SR / 2))
            out[i:i + blk] = signal.lfilter(bb, aa, x[i:i + blk])
        if beats > 1:
            sw = np.clip((t - 0.1) / 0.4, 0, 1)
            out += triangle(f * 2, n) * sw * 0.35
        env = adsr(n, 0.004, 0.18, 0.8 if ring else 0.6, 0.06 if ring else 0.04)
        return out * env
    return memo(('lead', nm, beats, ring), mk)

def carrier_note(nm, beats):
    def mk():
        n = int(beats * BEAT * 0.94); f = hz(nm)
        x = saw(f, n) + saw(f / 2, n) * 0.6 + saw(f * 1.003, n) * 0.4
        return lp(x, 1800) * adsr(n, 0.02, 0.1, 0.8, 0.05)
    return memo(('car', nm, beats), mk)

def speech(word): return memo(('sp', word), lambda: espeak(word, speed=130, pitch=45))

def vox_note(word, nm, beats):
    def mk():
        n = int(beats * BEAT * 0.94); sp = speech(word)
        if beats < 2:
            mod = fit(sp, n)
        else:
            tail = sp[len(sp) // 3: len(sp) * 3 // 4]
            sus = np.tile(tail, int(np.ceil(n / len(tail))) + 1)[:n]
            cross = min(len(sp) // 2, n)
            mod = np.concatenate([sp[:cross], sus[cross:]])[:n] * np.linspace(1, 0.55, n)
        f = hz(nm)
        car = saw(f, n) + saw(f / 2, n) * 0.6 + saw(f * 1.003, n) * 0.4 + 0.08 * rng.standard_normal(n)
        return vocode(mod, car) * adsr(n, 0.006, 0.05, 1.0, 0.03)
    return memo(('vox', word, nm, beats), mk)

def chop(word, nm, length=1.0):
    """vowel of a sung word, resampled to a new pitch, gated to a 16th (Wave Racer-style chop)"""
    def mk():
        src = vox_note(word, 'C#5', 1)
        mid = src[len(src) // 3: len(src) // 3 + int(S16 * 2)]
        ratio = hz(nm) / hz('C#5')
        y = signal.resample(mid, int(len(mid) / ratio))
        n = int(S16 * length)
        y = np.pad(y, (0, max(0, n - len(y))))[:n]
        return y * adsr(n, 0.002, 0.03, 0.8, 0.012)
    return memo(('chop', word, nm, length), mk)

# --- disco riff: dead-string mute + clav pluck + short octave bass hit, one little loop ---
def mute():
    return memo('mute', lambda: bp(karplus(180, int(0.06 * SR), decay=0.9, bright=0.3, seed=3), 300, 3000)
                * np.exp(-np.arange(int(0.06 * SR)) / SR * 60))
def clav(nm):
    def mk():
        n = int(0.22 * SR); f = hz(nm)
        x = karplus(f, n, decay=0.993, bright=0.9, seed=int(f)) * 0.8 + square(f, n) * 0.25 * np.exp(-np.arange(n) / SR * 30)
        return hp(x, 250) * adsr(n, 0.001, 0.08, 0.4, 0.03)
    return memo(('clav', nm), mk)
def oct_hit(nm):
    def mk():
        n = int(0.16 * SR); f = hz(nm)
        x = saw(f, n) + saw(f * 2, n) * 0.6
        return lp(x, 1400) * adsr(n, 0.002, 0.06, 0.3, 0.02)
    return memo(('oct', nm), mk)

RIFF_A = [0.5, 1.75, 2.5, 3.25]           # 1&, 2a, 3&, 4e
RIFF_B = [1.5, 2.75, 3.5]                  # 2&, 3a, 4&
def riff(b0, nbars, picked_only=False, gain=1.0):
    for b in range(b0, b0 + nbars):
        ch = chord_at(b); tones = CHORDS[ch][1]; root = CHORDS[ch][0]
        hits = RIFF_A if (b - b0) % 2 == 0 else RIFF_B
        for i, beat in enumerate(hits):
            s = at(b, beat)
            nm = midi(tones[(i * 2 + 1) % len(tones)]) + 12
            place(T['riff'], clav(nm), s, 0.7 * gain)
            if not picked_only:
                place(T['riff'], oct_hit(midi(root) + 12), s, 0.45 * gain)
        for beat in np.arange(0, 4, 0.5):       # dead-string mutes fill the 8ths, unpitched
            if all(abs(beat - h) > 0.2 for h in hits):
                place(T['riff'], mute(), at(b, beat + 0.25), 0.5 * gain)

# ================= parts =================
def drums(b0, nb, clap_on=True, hats=True, swing=False, kick_on=True, kill_before=None):
    for b in range(b0, b0 + nb):
        for beat in range(4):
            s = at(b, beat)
            if kick_on and not (kill_before is not None and b == kill_before - 1 and beat == 3):
                place(T['kick'], KICK, s)
            if clap_on and beat in (1, 3): place(T['clap'], CLAP, s, 0.8)
            if hats: place(T['hat'], HAT_O, s + BEAT / 2, 0.42)
            if swing:
                place(T['hat'], HAT_C, s + S16 * 1.2, 0.17)
                place(T['hat'], HAT_C, s + S16 * 3.2, 0.13)

def bass(b0, nb, dirty=False, quack=True, sub=True):
    for b in range(b0, b0 + nb):
        root = midi(CHORDS[chord_at(b)][0])
        for i in range(8):
            nm, ln = (root + 12, 0.4) if (i == 7 and b % 2 == 1) else (root, 0.42)
            s = at(b, i / 2)
            if sub: place(T['sub'], sub_note(nm, ln), s)
            if quack and i % 2 == 1: place(T['quack'], quack_note(nm, 0.4), s)
            if dirty: place(T['midbass'], midbass_note(nm, ln), s)

def pads(b0, nb, gain=1.0):
    for b in range(b0, b0 + nb): place(T['pad'], pad_bar(chord_at(b)), bs(b), gain)

def stabs(b0, nb, gain=0.5):
    for b in range(b0, b0 + nb):
        for i in (1, 3, 6): place(T['stab'], stab(chord_at(b)), at(b, i / 2), gain)

def hook(b0, forgotten=(), voice=True, ring_gone=False, ghost=False, upto=None):
    t = bs(b0)
    for word, nm, beats in HOOK[:upto]:
        if ghost: place(T['ghost'], carrier_note(nm, beats), t, 0.5)
        elif word in forgotten or not voice:
            place(T['lead'], lead_note(nm, beats, ring=(ring_gone and word == 'gone')), t, 0.6)
        else: place(T['vox'], vox_note(word, nm, beats), t, 0.9)
        t += beats * BEAT

def tease(b0):
    t = bs(b0)
    for word, nm, beats in HOOK[:6]:
        place(T['ghost'], carrier_note('F#4', min(beats, 0.5)), t, 0.35); t += beats * BEAT

def hear_chops(b0):
    """bars 21/23 style: A5-C#6-E6 on 3&, 3a, 4&, gated to 16ths, FM bell doubles the last"""
    for nm, beat in (('A5', 2.5), ('C#6', 2.75), ('E6', 3.5)):
        place(T['chop'], chop('hear', nm), at(b0, beat), 0.8)
    place(T['chop'], fm_bell(hz('E6'), int(0.9 * SR)) * 0.5, at(b0, 3.5), 0.6)

def answer(b0, nb, chops=True):
    phrase = [('C#5', .5), ('B4', .5), ('A4', 1), ('F#4', .5), ('E4', .5), ('F#4', 1),
              ('A4', .5), ('B4', .5), ('C#5', .5), ('E5', .5), ('C#5', 2)]
    for rep in range(nb // 2):
        if rep % 2 == 0:
            t = bs(b0 + rep * 2)
            for nm, beats in phrase:
                place(T['lead'], lead_note(nm, beats), t, 0.36); t += beats * BEAT
        elif chops:
            hear_chops(b0 + rep * 2); hear_chops(b0 + rep * 2 + 1)

def riser(b0, nb, g=0.35):
    n = int(nb * BAR)
    place(T['fx'], sweep_lp(rng.standard_normal(n), 300, 9000) * np.linspace(0, 1, n) ** 2, bs(b0), g)

def impact(b0):
    n = int(2.5 * SR); t = np.arange(n) / SR
    place(T['fx'], sine(55, n) * np.exp(-t * 2.5) + lp(rng.standard_normal(n), 1200) * np.exp(-t * 4) * 0.5, bs(b0), 0.55)

def radio_sweep(b0, beats=4):
    """Justice-style radio tuning: carriers whistle past, static flickers in and out"""
    n = int(beats * BEAT); t = np.arange(n) / SR
    f = 400 * (6 ** (np.sin(np.pi * t / t[-1] * 1.3)))
    whistle = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3
    static = bp(rng.standard_normal(n), 800, 5000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 7 * t)))
    blips = sum(np.sin(2 * np.pi * (900 + 300 * k) * t) * np.exp(-((t - k * 0.22) * 30) ** 2) for k in range(1, 8))
    place(T['fx'], (whistle + static * 0.5 + blips * 0.4) * np.linspace(0.3, 1, n), bs(b0), 0.5)

def future_flip(b0, nb):
    """half-time future bass: kick on 1, snare on 3, wide supersaw chord stabs bending up, 16th tremolo gate"""
    for b in range(b0, b0 + nb):
        ch = chord_at(b)
        place(T['kick'], KICK, at(b, 0)); place(T['kick'], KICK, at(b, 2.5), 0.7)
        place(T['snare'], SNARE, at(b, 2), 0.9)
        for beat in np.arange(0, 4, 0.5): place(T['hat'], HAT_C, at(b, beat + 0.25), 0.25)
        n = int(BAR); t = np.arange(n) / SR
        bend = 2 ** ((-1.0 * np.exp(-t * 18)) / 12)
        x = np.zeros(n)
        for nm in CHORDS[ch][1] + [CHORDS[ch][1][0][:-1] + '5']:
            f = hz(nm)
            for v in range(5):
                det = 2 ** ((v - 2) * 0.12 / 12)
                ph = 2 * np.pi * np.cumsum(f * det * bend) / SR
                x += np.sin(ph) * 0.3 + (2 * ((np.cumsum(f * det * bend) / SR) % 1) - 1) * 0.4
        x = lp(x, 5500) * tremolo_gate(n, S16, 0.6) * adsr(n, 0.005, 0.4, 0.75, 0.1)
        place(T['fb'], x, bs(b), 1.0)
        root = midi(CHORDS[ch][0])
        place(T['sub'], sub_note(root, 2), at(b, 0)); place(T['sub'], sub_note(root, 1.5), at(b, 2.5))
        for nm, beat in (('C#6', 1.0), ('A5', 1.5), ('E6', 3.0), ('C#6', 3.5)):  # the "hear" chop leads
            place(T['chop'], chop('hear', nm, 1.6), at(b, beat), 0.8)

def brass_hit(b0):
    """bar 69 beat one: ugly oversized low brass, midrange-only distortion, pitched-down tom. Choked before 'still'."""
    n = int(0.5 * BEAT * 0.98); t = np.arange(n) / SR
    x = sum(saw(hz(nm) * d, n) for nm in ('F#2', 'C#3', 'F#3') for d in (0.997, 1.0, 1.004))
    x = lp(x, 2500) * np.clip(t / 0.012, 0, 1)
    mid = np.tanh(4 * bp(x, 300, 2000)); x = x - bp(x, 300, 2000) + mid
    x[-int(0.004 * SR):] *= np.linspace(1, 0, int(0.004 * SR))
    place(T['brass'], x, bs(b0), 1.0)
    place(T['tom'], tom(55)[:n] * np.linspace(1, 0.6, n), bs(b0), 1.0)

def gone_stutter(b0):
    """twelve identical 16th slices of 'gone' across beats 1-3: a buffer stuck on the word"""
    sl = vox_note('gone', 'C#5', 3)[:int(S16)].copy()
    sl *= adsr(len(sl), 0.002, 0.02, 0.9, 0.006)
    for k in range(12): place(T['vox'], sl, bs(b0) + k * S16, 0.95)

# ================= arrangement: agreed map (1-indexed in comments) =================
# 1-8 intro: kick, filtered stabs, wordless tease
drums(0, 8, clap_on=False, hats=False)
stabs(0, 8, 0.45); tease(4); tease(6)
# 9-16 the disco riff arrives; bass opens up
drums(8, 8, kill_before=16); riff(8, 8); bass(8, 8); stabs(12, 4, 0.35); riser(12, 4, 0.25)
# 17-20 CHORUS 1: full hook twice
impact(16); drums(16, 4); bass(16, 4); pads(16, 4); stabs(16, 4, 0.4); riff(16, 4, gain=0.5)
hook(16); hook(18)
# 21-28 answer, with "hear" chops in the gaps
drums(20, 8); bass(20, 8); pads(20, 8, 0.8); riff(20, 8, gain=0.7); answer(20, 8)
# 29-40 breakdown: pad + carrier says "I still hear you" once; rebuild with kick
pads(28, 12, 0.9); hook(32, ghost=True, upto=4)
drums(36, 4, clap_on=False, hats=False, kill_before=40); drums(38, 2, hats=True, kick_on=False)
riff(36, 4, picked_only=True, gain=0.6); riser(36, 4)
# 41-44 CHORUS 2: drop "still", then "words"; chop answers the first missing "still"
impact(40); drums(40, 4, swing=True); bass(40, 4); pads(40, 4); stabs(40, 4, 0.4); riff(40, 4, gain=0.5)
hook(40, {'still'}); hook(42, {'still', 'words'})
place(T['chop'], chop('hear', 'A5'), at(41, 3.5), 0.7); place(T['chop'], chop('hear', 'A4'), at(41, 3.75), 0.6)
# 45-48 half-time future bass flip
future_flip(44, 4)
# 49-52 snap back to four-on-the-floor
drums(48, 4, swing=True); bass(48, 4); pads(48, 4); riff(48, 4); answer(48, 4)
# 53-68 false ending: radio sweep in, pad + ghost; picked-string + handclap fakeout; kick returns; tape-stop end of 68
radio_sweep(51, 4)
pads(52, 8, 0.8); hook(56, ghost=True, upto=4)
riff(60, 2, picked_only=True)
for b in (60, 61): place(T['clap'], CLAP, at(b, 2), 0.9)
drums(62, 6, swing=True); riff(62, 6); pads(62, 6, 0.7); riser(64, 4)
# 69-72 CHORUS 3: ugly downbeat, drop "hear" then "gone", C# rings. Dirty mid-bass.
impact(68); brass_hit(68)
drums(68, 11, swing=True); bass(68, 11, dirty=True); pads(68, 11); stabs(68, 11, 0.45); riff(68, 11, gain=0.6)
hook(68, {'still', 'words', 'hear'}); hook(70, {'still', 'words', 'hear', 'gone'}, ring_gone=True)
# 73-79 groove keeps running
answer(72, 6)
# 80: "gone" stutter on beats 1-3, then everything dies on beat 4
drums(79, 1, swing=True, kill_before=80); bass(79, 1); pads(79, 1); gone_stutter(79)
# 81-84 the synth plays the whole hook, no ghost vocal
impact(80); drums(80, 8, swing=True); bass(80, 8, dirty=True); pads(80, 4); stabs(80, 8, 0.45)
hook(80, voice=False); hook(82, voice=False, ring_gone=True)
# 85-88 the disco riff carries it home. Hard cut.
riff(84, 4); pads(84, 4, 0.7)

# ================= automation =================
def filt(b0, nb, f0, f1, k):
    s, e = int(bs(b0)), int(bs(b0 + nb)); T[k][s:e] = sweep_lp(T[k][s:e], f0, f1)
filt(0, 8, 400, 2600, 'stab')
filt(8, 8, 900, 5000, 'riff')        # riff low-pass opens 900 Hz -> 5 kHz over 9-16
filt(28, 12, 900, 6000, 'pad')
filt(52, 8, 700, 3000, 'pad')

# sidechain everything melodic off the kick
kick_on = np.convolve(np.abs(T['kick']) > 0.05, np.ones(int(BEAT)), 'same') > 0
sc = np.where(kick_on, sidechain_env(N, BEAT, depth=0.8, release=0.25), 1.0)
for k in ('sub', 'quack', 'midbass', 'stab', 'riff'): T[k] *= sc
T['pad'] *= 0.35 + 0.65 * sc

# ================= mix =================
def norm(x): return x / (np.abs(x).max() + 1e-9)
dly = 0.75 * 60 / BPM
P = {}
pad = norm(T['pad'])
P['padL'] = reverb(phaser(chorus(pad, phase=0.0), mix=0.35), 2.4, 0.33)
P['padR'] = reverb(phaser(chorus(pad, phase=np.pi / 2), rate=0.27, mix=0.35), 2.4, 0.33)
P['vox'] = reverb(delay(norm(T['vox']), dly, 0.3, 0.2), 1.6, 0.16)
P['lead'] = delay(norm(T['lead']), dly, 0.28, 0.16)
P['chop'] = reverb(delay(norm(T['chop']), dly / 1.5, 0.35, 0.3), 1.8, 0.25)
P['stab'] = reverb(norm(T['stab']), 1.2, 0.2)
P['clap'] = reverb(norm(T['clap']), 1.0, 0.2)
P['snare'] = reverb(norm(T['snare']), 1.4, 0.25)
fb = norm(T['fb']); P['fbL'] = chorus(fb, phase=0); P['fbR'] = chorus(fb, phase=np.pi)
P['riffL'] = chorus(norm(T['riff']), mix=0.3)
P['riffR'] = chorus(norm(T['riff']), mix=0.3, phase=np.pi)
for k in T:
    if k not in ('pad', 'fb', 'riff'): P.setdefault(k, norm(T[k]))

# breakdowns and the fakeout were mixed near-silent: lift them to a real breakdown level
def lift(keys, b0, b1, g):
    a, e = int(bs(b0)), int(bs(b1))
    ramp = int(0.25 * BEAT)
    w = np.ones(e - a) * g; w[:ramp] = np.linspace(1, g, ramp); w[-ramp:] = np.linspace(g, 1, ramp)
    for k in keys: P[k][a:e] *= w
for (b0, b1) in ((28, 36), (52, 60)):
    lift(['padL', 'padR'], b0, b1, 4.5); lift(['ghost'], b0, b1, 2.5)
lift(['riffL', 'riffR'], 60, 62, 4.0); lift(['clap'], 60, 62, 1.6)
lift(['riffL', 'riffR'], 36, 40, 2.5)

G = {'kick': 0.95, 'snare': 0.5, 'clap': 0.38, 'hat': 0.22, 'tom': 0.6, 'sub': 0.55, 'quack': 0.30,
     'midbass': 0.22, 'stab': 0.24, 'vox': 0.62, 'chop': 0.34, 'ghost': 0.3, 'lead': 0.44,
     'brass': 0.55, 'fx': 0.26}
PAN = {'hat': 0.25, 'stab': -0.2, 'lead': 0.1, 'chop': -0.15}
L = np.zeros(N); R = np.zeros(N)
for k, g in G.items():
    p = PAN.get(k, 0.0); L += P[k] * g * (1 - p); R += P[k] * g * (1 + p)
L += P['padL'] * 0.30; R += P['padR'] * 0.30
L += P['fbL'] * 0.36; R += P['fbR'] * 0.36
L += P['riffL'] * 0.34 * 1.15; R += P['riffR'] * 0.34 * 0.85

out = master(L, R)
# bar 80 beat 4: kill everything, tails included
k0, k1 = int(at(79, 3)), int(bs(80))
out[k0:k1] = 0
# tape-stop on the last beat of bar 68
out = tape_stop(out, at(67, 3), BEAT)
out = out[:int(TOTAL * BAR)]
out[-64:] *= np.linspace(1, 0, 64)[:, None]
name = sys.argv[1] if len(sys.argv) > 1 else 'context_window_v3'
sf.write(f'/home/claude/band/{name}.wav', out, SR)
print('wrote', name, round(len(out) / SR, 1), 'sec')
