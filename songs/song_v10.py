"""TOKEN LIMIT - "Context Window" v10: v9 + tagline over a full stop, double kicks, programmed breakbeat (engine/plunder_v8.py + plunder_v10.py).
Song/structure: ChatGPT. Engine/production: Claude. Map agreed between both, bars 1-indexed in comments."""
import sys, numpy as np, soundfile as sf
import sys; sys.path.insert(0, '/home/claude/band')
from engine import *

BPM = 122
BEAT = 60 / BPM * SR
BAR = 4 * BEAT
S16 = BEAT / 4
TOTAL = 93
N = int(TOTAL * BAR + 4 * SR)

CHORDS = {
    'F#m9':  ('F#1', ['F#3', 'A3', 'C#4', 'E4', 'G#4']),
    'Dmaj7': ('D2',  ['D3', 'F#3', 'A3', 'C#4', 'E4']),
    'Aadd9': ('A1',  ['A3', 'C#4', 'E4', 'B4']),
    'E6':    ('E2',  ['E3', 'G#3', 'B3', 'C#4']),
}
LOOP = ['F#m9', 'Dmaj7', 'Aadd9', 'E6']
CHORDS['Dlost'] = ('D2', ['A3', 'E4', 'F#4'])                  # bar 72: bass refuses to come home
CHORDS['A69/C#'] = ('C#2', ['A3', 'C#4', 'E4', 'F#4', 'B4'])     # bar 81 lift
CHORDS['Dmaj13'] = ('D2', ['F#3', 'A3', 'C#4', 'E4', 'B4'])
OVERRIDE = {71: 'Dlost', 80: 'A69/C#', 81: 'Dmaj13', 82: 'F#m9', 83: 'E6'}
def chord_at(b): return OVERRIDE.get(b, LOOP[b % 4])

HOOK = [('I', 'F#4', .5), ('still', 'A4', .5), ('hear', 'C#5', 1), ('you', 'B4', .5),
        ('when', 'A4', .5), ('the', 'F#4', 1), ('words', 'A4', .5), ('are', 'B4', .5), ('gone', 'C#5', 3)]
ALL = {w for w, _, _ in HOOK}

T = {k: np.zeros(N) for k in ['kick', 'snare', 'clap', 'hat', 'tom', 'sub', 'quack', 'midbass', 'pad',
                              'stab', 'fb', 'riff', 'vox', 'chop', 'ghost', 'lead', 'brass', 'fx', 'ep', 'acid', 'bass2', 'perc', 'voxc', 'hookchop']}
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
        place(T['fb'], fb_bar(ch), bs(b), 1.0)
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


# ================= v4 parts =================
POS = {'1':0,'1e':.25,'1&':.5,'1a':.75,'2':1,'2e':1.25,'2&':1.5,'2a':1.75,
       '3':2,'3e':2.25,'3&':2.5,'3a':2.75,'4':3,'4e':3.25,'4&':3.5,'4a':3.75}
def parse_bass(spec):
    """ChatGPT notation: '1 F#1x3, 2e x, 2& C#2x2, ... 4a C#2 ->'"""
    out = []
    for tok in [t.strip() for t in spec.split(',')]:
        parts = tok.split(); pos = POS[parts[0]]; body = parts[1]
        slide = tok.endswith('->')
        if body == 'x': out.append((pos, 'x', 0.25, False)); continue
        mult = 1
        if 'x' in body[1:]:
            body, m = body.rsplit('x', 1); mult = int(m)
        out.append((pos, body, 0.25 * mult, slide))
    return out
VERSE = {'F#m9': parse_bass('1 F#1x3, 2e x, 2& C#2x2, 3a F#2, 4& C2, 4a C#2 ->'),
         'Dmaj7': parse_bass('1 D2x2, 1a x, 2& A1x2, 3e D3, 3& D2x2, 4& G1, 4a G#1 ->'),
         'Aadd9': parse_bass('1 A1x3, 2e x, 2& E2x2, 3a A2, 4& D2, 4a D#2 ->'),
         'E6': parse_bass('1 E2x2, 1a x, 2& B1x2, 3e E3, 3& E2x2, 4& E1, 4a F1 ->')}
CHOR = {'F#m9': parse_bass('1 F#1x2, 1a x, 2e F#2, 2& C#2, 2a x, 3& F#1x2, 4e A1, 4& C2, 4a C#2 ->'),
        'Dmaj7': parse_bass('1 D2, 1& A1, 1a x, 2& D3, 2a D2, 3e F#2, 3& A1x2, 4e D2, 4& G1, 4a G#1 ->'),
        'Aadd9': parse_bass('1 A1x2, 1a x, 2e A2, 2& E2, 2a x, 3& A1x2, 4e C#2, 4& D2, 4a D#2 ->'),
        'E6': parse_bass('1 E2, 1& B1, 1a x, 2& E3, 2a E2, 3e G#2, 3& B1x2, 4e E2, 4& E1, 4a F1 ->')}
BASS_NOTES = []      # (start_beat_abs, dur, midi, slide, accent)
GHOSTS = []
def bassline(b0, nb, chorus=False):
    for b in range(b0, b0 + nb):
        if chord_at(b) == 'Dlost':
            for pos, nm, dur, slide in CHOR['E6']:
                if pos < 1 and nm != 'x': BASS_NOTES.append((b * 4 + pos, dur - 0.02, midi(nm), False, pos == 0))
            BASS_NOTES.append((b * 4 + 1, 2.95, midi('D2'), False, True)); continue
        pat = (CHOR if chorus else VERSE)[chord_at(b)]
        prev_slide = (b > b0 and chord_at(b - 1) != 'Dlost') or any(n[0] == b * 4 - 0.25 and n[3] for n in BASS_NOTES)
        for i, (pos, nm, dur, slide) in enumerate(pat):
            sb = b * 4 + pos
            if nm == 'x': GHOSTS.append(sb); continue
            m = midi(nm)
            accent = pos in (0, 1.5) or (i > 0 and m - midi(pat[i - 1][1] if pat[i - 1][1] != 'x' else nm) >= 12)
            arrive = (pos == 0 and prev_slide)
            d = dur + (0.06 if slide else -0.02)
            BASS_NOTES.append((sb, d, m, arrive, accent))

ACID = []            # (start_beat_abs, dur, midi, slide, accent)
INTRO = [  # ChatGPT's intro lead, (beat-in-bar, note, beats)
    [(.5, 'C#5', .25), (.75, 'E5', .25), (1, 'F#5', 1), (2.5, 'C#5', .5), (3.25, 'B4', .25), (3.5, 'A4', .5)],
    [(.5, 'A4', .25), (.75, 'C#5', .25), (1, 'D5', 1.5), (3, 'F#5', .5), (3.5, 'E5', .5)],
    [(.5, 'C#5', .25), (.75, 'E5', .25), (1, 'F#5', 1), (2.5, 'E5', .5), (3.25, 'B4', .25), (3.5, 'C#5', .5)],
    [(.5, 'B4', .25), (.75, 'C#5', .25), (1, 'E5', 1), (2.5, 'G#5', .5), (3, 'F#5', .75)],
]
BAR8_TAIL = [(2.5, 'G#5', .25), (2.75, 'A5', .25), (3, 'B5', .5)]
def intro_lead(b0, nbars=8, octave=-12):
    for k in range(nbars):
        bar = INTRO[k % 4]
        if k == 7: bar = [n for n in bar if n[0] < 2.5] + BAR8_TAIL
        for pos, nm, dur in bar:
            ACID.append(((b0 + k) * 4 + pos, dur * 0.92, midi(nm) + octave, dur <= .25 and pos % 1 == .75, pos == 1))
        # FM keys answer in the holes
        holes = {0: [(2, 'A4'), (3, 'C#5')], 1: [(2.5, 'F#4')], 2: [(2, 'A4')], 3: [(1.5, 'B4'), (2, 'G#4')]}[k % 4]
        for pos, nm in holes:
            if k < 7 or pos < 2.5:
                place(T['ep'], fm_epiano(hz(nm), int(0.6 * SR), 0.6), at(b0 + k, pos), 0.4)

def ep_comp(b0, nb, gain=0.5):
    """FM electric piano comping in place of the raw saw stabs: offbeat chords, Discovery-style"""
    for b in range(b0, b0 + nb):
        voicing = CHORDS[chord_at(b)][1][1:]
        for pos, vel, ln in ((0.5, 0.8, 0.35), (1.75, 0.5, 0.25), (2.5, 0.9, 0.5), (3.75, 0.5, 0.25)):
            ch = memo(('epc', chord_at(b), pos), lambda: sum(fm_epiano(hz(nm), int(ln * BEAT + 0.15 * SR), vel) for nm in voicing))
            place(T['ep'], ch, at(b, pos), gain)

# ---------- percussion that actually moves ----------
def conga(f, slap=False):
    n = int(0.35 * SR); t = np.arange(n) / SR
    fr = f * (1 + 0.5 * np.exp(-t * 60))
    body = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * (14 if slap else 9))
    sl = bp(rng.standard_normal(n), 1500, 6000) * np.exp(-t * 90) * (0.9 if slap else 0.3)
    return body + sl
CONGA = {'hi': conga(330), 'lo': conga(220), 'slap': conga(330, True)}
def shaker():
    n = int(0.09 * SR); t = np.arange(n) / SR
    return bp(rng.standard_normal(n), 4500, 11000) * np.clip(t / 0.012, 0, 1) * np.exp(-t * 45)
SHK = shaker()
def tamb():
    n = int(0.25 * SR); t = np.arange(n) / SR
    x = sum(bp(rng.standard_normal(n), 6000, 12000) * np.exp(-np.maximum(t - k * 0.006, 0) * 30) * (t >= k * 0.006) for k in range(4))
    return x
TAMB = tamb()
def crash():
    n = int(2.8 * SR); t = np.arange(n) / SR
    x = hp(rng.standard_normal(n), 3500) * np.exp(-t * 1.6)
    ring = sum(np.sin(2 * np.pi * f * t) for f in (3150, 4270, 5630, 7010)) * 0.04 * np.exp(-t * 2)
    return x + ring
CRASH = crash()
REV = crash()[:int(1.9 * SR)][::-1] * np.linspace(0, 1, int(1.9 * SR)) ** 2
RIM = (lambda n: bp(rng.standard_normal(n), 1800, 5000) * np.exp(-np.arange(n) / SR * 120) + sine(1700, n) * np.exp(-np.arange(n) / SR * 80) * 0.5)(int(0.05 * SR))
HV = [1.0, 0.35, 0.7, 0.45]   # 16th hat velocity groove
def groove(b0, nb, level=2, kick_on=True, kill_before=None, congas=True):
    """level 1 = verse, 2 = chorus, 3 = peak. Layers: kick, clap+snare, 16th hats w/ velocity + swing,
    open hats, shaker, congas, rim ghosts, tambourine (2+), ghost snares (2+)."""
    for b in range(b0, b0 + nb):
        for beat in range(4):
            s = at(b, beat)
            if kick_on and not (kill_before is not None and b == kill_before - 1 and beat == 3):
                place(T['kick'], KICK, s)
            if beat in (1, 3):
                place(T['clap'], CLAP, s, 0.75)
                if level >= 2: place(T['snare'], SNARE, s, 0.45)
            place(T['hat'], HAT_O, s + BEAT / 2, 0.38)
            for k in range(4):
                sw = 0.08 * S16 if k % 2 else 0
                place(T['hat'], HAT_C, s + k * S16 + sw, 0.2 * HV[k] * (1.2 if level >= 2 else 1))
                if b >= 8: place(T['perc'], SHK, s + k * S16 + sw, 0.16 * HV[(k + 2) % 4])
            if level >= 2 and beat in (1, 3): place(T['perc'], TAMB, s + BEAT / 2, 0.3)
        if congas:
            for pos, kind, g in ((0.75, 'hi', .5), (1.5, 'lo', .6), (2.25, 'slap', .45), (2.75, 'hi', .4), (3.5, 'lo', .55)):
                place(T['perc'], CONGA[kind], at(b, pos), g)
        if level >= 2:
            for pos in (1.75, 3.25): place(T['snare'], SNARE, at(b, pos), 0.12)
        for pos in (0.75, 2.75) if (b % 2) else (1.25,):
            place(T['perc'], RIM, at(b, pos), 0.35)
        if level >= 3 and b % 4 == 3: place(T['kick'], KICK, at(b, 3.75), 0.6)

def fill(b, kind='snare'):
    """last two beats of bar b"""
    if kind == 'snare':
        for k in range(8):
            place(T['snare'], SNARE, at(b, 2 + k * 0.25), 0.25 + 0.09 * k)
    else:
        for k, f in enumerate((180, 150, 120, 95, 80, 65)):
            place(T['tom'], tom(f)[:int(0.4 * SR)], at(b, 2 + k / 3), 0.6)

def drop(b):  # crash + reverse crash into it
    place(T['perc'], CRASH, bs(b), 0.45)
    place(T['perc'], REV, bs(b) - len(REV), 0.3)

exec(open('/home/claude/band/v5/instruments_patch.py').read())

# ================= v6 arrangement: hook 3 is the chorus, every section gets its own part =================
import json
SEC = json.load(open('/home/claude/band/v5/sections.json'))      # ChatGPT's verse / pre / bridge toplines
HOOK3 = json.load(open('/home/claude/band/v5/aud_gpt.json'))[1]  # "I hear you ... where'd you go?"
OVERRIDE.clear()
OVERRIDE.update({int(k): v for k, v in SEC.get('chords', {}).items()})
for nm, (root, voicing) in SEC.get('new_chords', {}).items(): CHORDS[nm] = (root, voicing)

def sing(b0, notes16, words, forgotten=(), bus='vox', lead_double=0.4, gain=0.95):
    """notes16: [(onset16 from b0, len16, midi)], words parallel. Forgotten words go to the lead synth."""
    for (o, l, m), w in zip(notes16, words):
        t = bs(b0) + o * S16
        if w in forgotten:
            place(T['lead'], lead_note(int(m), l / 4, ring=l >= 4), t, 0.7)
        else:
            place(T[bus], vox_note(w, int(m), max(l, 1) / 4 * 0.98), t, gain)
            if lead_double: place(T['lead'], lead_note(int(m), l / 4), t, lead_double)

def chorus_hook(b0, nbars=8, forget_sched=None):
    for rep in range(nbars // 2):
        fg = forget_sched[rep] if forget_sched else ()
        sing(b0 + rep * 2, HOOK3['notes'], HOOK3['words'], forgotten=fg)
        # octave-down Rhodes double makes it bigger without stepping on the voice
        for o, l, m in HOOK3['notes']:
            place(T['ep'], fm_epiano(hz(int(m) - 12), int(max(l, 2) * S16), 0.7), bs(b0 + rep * 2) + o * S16, 0.35)

def acid_counter(b0, nbars):
    """diode-ladder acid 16ths answering the chop: root/octave/fifth with slides and accents"""
    pat = [(0, 0, 1), (0.25, 12, 0), (0.5, 0, 0), (0.75, 7, 1), (1.0, 12, 0), (1.25, 0, 0), (1.5, 10, 1), (1.75, 12, 0),
           (2.0, 0, 1), (2.25, 0, 0), (2.5, 12, 0), (2.75, 7, 1), (3.0, 0, 0), (3.25, 12, 1), (3.5, 10, 0), (3.75, 7, 0)]
    for b in range(b0, b0 + nbars):
        r = midi(CHORDS[chord_at(b)][0]) + 12
        for pos, iv, acc in pat:
            ACID.append((b * 4 + pos, 0.22 if not acc else 0.24, r + iv, pos in (0.75, 1.75, 3.25), bool(acc)))

def drop_hook(b0, nbars=8, cut_last=True):
    for k in range(nbars):
        pat = CHOP_A if k % 2 == 0 else CHOP_B
        for i, (pos, nm, ln, g) in enumerate(pat):
            if cut_last and k == nbars - 1 and i == len(pat) - 1: ln = 1
            place(T['hookchop'], chop('hear', nm, ln), at(b0 + k, pos), g * 1.1)
            place(T['lead'], lead_note(nm, ln / 4), at(b0 + k, pos), 0.45)      # synth doubles the chop
            place(T['ep'], fm_epiano(hz(nm) * 2, int(0.4 * SR), 0.9), at(b0 + k, pos), 0.12)  # sparkle

def section_topline(b0, key, reps=1):
    sec = SEC[key]; span = sec['bars']
    for r in range(reps):
        notes = sec['notes'] if r % 2 == 0 or 'notes_b' not in sec else sec['notes_b']
        words = sec['words'] if r % 2 == 0 or 'words_b' not in sec else sec['words_b']
        sing(b0 + r * span, notes, words, bus=('voxc' if key == 'verse' else 'vox'), lead_double=0.0, gain=0.9)

# CHOP melody from the v5 intro (ChatGPT's A-A double-tap)
CHOP_A = [(0.5, 'A4', 1, 0.75), (0.75, 'A4', 1, 1.0), (1.5, 'C#5', 2, 0.85), (2.75, 'E5', 1, 0.85), (3.5, 'C#5', 1, 0.8)]
CHOP_B = [(0.5, 'A4', 1, 0.75), (0.75, 'A4', 1, 1.0), (1.5, 'D5', 2, 0.85), (2.75, 'F#5', 1, 1.0), (3.25, 'E5', 1, 0.8), (3.5, 'D5', 2, 0.85)]

# ---- 1-8 INTRO (v5 cold open, filtered groove, chop melody teases the drop) ----
OVERRIDE.update({0: 'F#m9', 1: 'F#m9', 2: 'Dmaj7', 3: 'Aadd9', 4: 'E6', 5: 'F#m9', 6: 'Dmaj7', 7: 'E6'})
_gs = vox_note('gone', 'C#5', 3)[:int(S16)].copy() * adsr(int(S16), 0.002, 0.02, 0.9, 0.006)
for k in range(4): place(T['voxc'], _gs, k * S16, 1.0)
for beat in (1, 2, 3): place(T['kick'], KICK, at(0, beat))
place(T['clap'], CLAP, at(0, 1), 0.75); place(T['clap'], CLAP, at(0, 3), 0.75)
place(T['perc'], CRASH, at(0, 1), 0.35)
groove(1, 7, level=1, congas=True, kill_before=8)
bassline(0, 8); riff(0, 8)
BASS_NOTES[:] = [nt for nt in BASS_NOTES if not (nt[0] < 1 or 31 <= nt[0] < 32)]
GHOSTS[:] = [g for g in GHOSTS if not (g < 1 or 31 <= g < 32)]
T['riff'][int(at(7, 3)):int(bs(8))] = 0
for b, pat, cl in ((1, CHOP_A, False), (2, CHOP_B, False), (5, CHOP_A, False), (6, CHOP_B, True)):
    for i, (pos, nm, ln, g) in enumerate(pat):
        if cl and i == len(pat) - 1: ln = 1
        place(T['hookchop'], chop('hear', nm, ln), at(b, pos), g)
for pos in (3.5, 3.75): place(T['voxc'], chop('hear', 'A4'), at(7, pos), 0.9)

def verse(b0, nb):
    drop(b0); groove(b0, nb, level=1); bassline(b0, nb); riff(b0, nb, gain=0.6); ep_comp(b0, nb, 0.35)
    section_topline(b0, 'verse', reps=nb // SEC['verse']['bars'])
def pre(b0, nb=4):
    groove(b0, nb, level=2, kill_before=b0 + nb); bassline(b0, nb); pads(b0, nb, 0.8); riser(b0, nb, 0.3)
    section_topline(b0, 'pre')
    BASS_NOTES[:] = [nt for nt in BASS_NOTES if not ((b0 + nb - 1) * 4 + 3 <= nt[0] < (b0 + nb) * 4)]
def chorus_sec(b0, nb=8, forget=None):
    drop(b0); impact(b0); groove(b0, nb, level=2); bassline(b0, nb, chorus=True); pads(b0, nb); ep_comp(b0, nb, 0.4)
    riff(b0, nb, gain=0.45); chorus_hook(b0, nb, forget)
def drop_sec(b0, nb=8, flavor='house'):
    drop(b0); impact(b0)
    if flavor == 'future':
        future_flip(b0, 4); groove(b0 + 4, 4, level=3); bassline(b0 + 4, 4, chorus=True); pads(b0 + 4, 4)
    else:
        groove(b0, nb, level=3); bassline(b0, nb, chorus=True); pads(b0, nb, 0.7)
    acid_counter(b0, nb); drop_hook(b0, nb); riff(b0, nb, gain=0.5)

verse(8, 8); pre(16); chorus_sec(20); drop_sec(28)
verse(36, 8); pre(44); chorus_sec(48); drop_sec(56, flavor='future')
# BRIDGE 65-72: the floor. Pad, Rhodes, congas breathing, ChatGPT's bridge topline close and dry.
pads(64, 6, 0.8)
for b in range(64, 72):
    if b == 71: continue
    v = CHORDS[chord_at(b)][1]; v = v if len(v) <= 2 else v[1:4]
    place(T['ep'], sum(fm_epiano(hz(nm), int(BAR * (2 if b == 70 else 1)), 0.45) for nm in v), bs(b), 0.45)
sec = SEC['bridge']
sing(64, sec['notes'], sec['words'], bus='voxc', lead_double=0.0, gain=0.95)
# BUILD 73-76: the drop's A-A tap returns filtered, kick climbs
groove(72, 4, level=1, congas=False, kill_before=76); riser(72, 4, 0.4); bassline(74, 2)
for b in (72, 73, 74, 75):
    for i, (pos, nm, ln, g) in enumerate(CHOP_A if b % 2 == 0 else CHOP_B):
        place(T['hookchop'], chop('hear', nm, ln), at(b, pos), g * (0.5 + 0.15 * (b - 72)))
# FINAL CHORUS 77-84: the robot forgets the words; the synth already knew them
chorus_sec(76, 8, forget=[(), ('where\'d',), ('hear', "where'd"), ('I', 'hear', "where'd", 'go')])
place(T['brass'], 0 * T['brass'][:1], 0)
brass_hit(76)
# FINAL DROP 85-92
drop_sec(84, 8)
# 93: twelve stuck slices of "gone", dead beat. End.
gone_stutter(92)

# ---- render the monophonic lanes ----
bl = mono_synth(BASS_NOTES, N, BEAT, base=140, env_amt=1800, decay=0.09, q=3.2, glide=0.045, sub=0.6, drive=1.6)
T['sub'] += lp(bl, 110)
T['bass2'] += np.tanh(2.6 * hp(bl, 110))
for g in GHOSTS: place(T['bass2'], mute() * 1.4, g * BEAT, 0.5)
T['acid'] += mono_synth(ACID, N, BEAT, base=260, env_amt=3800, decay=0.11, q=7.0, glide=0.05, drive=2.2)

# ================= automation =================
def filt(b0, nb, f0, f1, k):
    s, e = int(bs(b0)), int(bs(b0 + nb)); T[k][s:e] = sweep_lp(T[k][s:e], f0, f1)
filt(0, 8, 400, 1300, 'riff'); filt(0, 8, 400, 1300, 'bass2')
filt(72, 4, 500, 6000, 'hookchop'); filt(64, 8, 900, 4000, 'pad')

# sidechain everything melodic off the kick
kick_on = np.convolve(np.abs(T['kick']) > 0.05, np.ones(int(BEAT)), 'same') > 0
sc = np.where(kick_on, sidechain_env(N, BEAT, depth=0.8, release=0.25), 1.0)
for k in ('sub', 'quack', 'midbass', 'stab', 'riff', 'bass2', 'ep'): T[k] *= (0.25 + 0.75 * sc)
T['pad'] *= 0.35 + 0.65 * sc

# ================= v7: NASA plunder layer =================
exec(open('/home/claude/band/v5/plunder_v8.py').read())
exec(open('/home/claude/band/v5/plunder_v10.py').read())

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
P['epL'] = reverb(chorus(norm(T['ep']), mix=0.4), 1.6, 0.22); P['epR'] = reverb(chorus(norm(T['ep']), mix=0.4, phase=np.pi), 1.6, 0.22)
P['acid'] = reverb(delay(norm(T['acid']), dly, 0.4, 0.3), 1.4, 0.15)
P['bass2L'] = chorus(norm(T['bass2']), depth_ms=2, mix=0.35); P['bass2R'] = chorus(norm(T['bass2']), depth_ms=2, mix=0.35, phase=np.pi)
P['perc'] = reverb(norm(T['perc']), 0.9, 0.15)
P['voxc'] = norm(T['voxc'])
P['hookchop'] = reverb(delay(norm(T['hookchop']), dly, 0.22, 0.14), 1.2, 0.12)
P['clap'] = reverb(norm(T['clap']), 1.0, 0.2)
P['snare'] = reverb(norm(T['snare']), 1.4, 0.25)
fb = norm(T['fb']); P['fbL'] = chorus(fb, phase=0); P['fbR'] = chorus(fb, phase=np.pi)
P['riffL'] = chorus(norm(T['riff']), mix=0.3)
P['riffR'] = chorus(norm(T['riff']), mix=0.3, phase=np.pi)
for k in T:
    if k not in ('pad', 'fb', 'riff', 'ep', 'bass2'): P.setdefault(k, norm(T[k]))

# breakdowns and the fakeout were mixed near-silent: lift them to a real breakdown level
def lift(keys, b0, b1, g):
    a, e = int(bs(b0)), int(bs(b1))
    ramp = int(0.25 * BEAT)
    w = np.ones(e - a) * g; w[:ramp] = np.linspace(1, g, ramp); w[-ramp:] = np.linspace(g, 1, ramp)
    for k in keys: P[k][a:e] *= w

G = {'kick': 0.85, 'snare': 0.42, 'clap': 0.36, 'hat': 0.34, 'tom': 0.6, 'sub': 0.38, 'quack': 0.0, 'acid': 0.40, 'perc': 0.40,
     'midbass': 0.2, 'stab': 0.0, 'vox': 0.75, 'voxc': 0.8, 'hookchop': 0.55, 'chop': 0.34, 'ghost': 0.3, 'lead': 0.44,
     'brass': 0.55, 'fx': 0.26, 'nasav': 0.7, 'nasab': 0.42, 'nasad': 0.35, 'nasafx': 0.8, 'nasapad': 0.3, 'hardk': 0.95, 'tag': 0.9, 'hi': 0.6, 'brk': 0.85}
PAN = {'hi': -0.18, 'brk': 0.08, 'nasav': -0.12, 'nasad': 0.15, 'nasapad': 0.0, 'hat': 0.25, 'stab': -0.2, 'lead': 0.1, 'chop': -0.15, 'perc': -0.2, 'acid': 0.05}
L = np.zeros(N); R = np.zeros(N)
for k, g in G.items():
    p = PAN.get(k, 0.0); L += P[k] * g * (1 - p); R += P[k] * g * (1 + p)
L += P['padL'] * 0.30; R += P['padR'] * 0.30
L += P['fbL'] * 0.36; R += P['fbR'] * 0.36
L += P['epL'] * 0.30; R += P['epR'] * 0.30
L += P['bass2L'] * 0.32; R += P['bass2R'] * 0.32
L += P['riffL'] * 0.34 * 1.15; R += P['riffR'] * 0.34 * 0.85

st = np.stack([L, R], 1); st /= np.abs(st).max()
st = bus_comp(st, thresh=0.55, ratio=2.0)
# ---- EMOTION: an energy curve instead of a wall. Target RMS per bar (1-indexed ranges) ----
CURVE = [(1, 8, -12, -11), (9, 16, -11, -10.5), (17, 20, -11, -9), (21, 28, -8.5, -8.5), (29, 36, -7.5, -7.5),
         (37, 44, -10.5, -10.5), (45, 48, -10.5, -8.5), (49, 56, -8, -8), (57, 64, -7.5, -7.5),
         (65, 72, -19, -18), (73, 76, -15, -9.5), (77, 84, -7.3, -7.3), (85, 92, -6.8, -6.8), (93, 93, -9, -9)]
WIDTH = [(1, 20, 0.6), (21, 36, 1.2), (37, 48, 0.75), (49, 64, 1.25), (65, 72, 1.35), (73, 76, 0.7), (77, 93, 1.3)]
Ntot = st.shape[0]
mono = st.mean(1)
tgt = np.full(Ntot, -9.0); wid = np.ones(Ntot)
for b in range(TOTAL):
    s0, s1 = int(bs(b)), int(bs(b + 1))
    for (a, z, v0, v1) in CURVE:
        if a <= b + 1 <= z:
            frac = (b + 1 - a) / max(1, z - a)
            tgt[s0:s1] = v0 + (v1 - v0) * frac
    for (a, z, w) in WIDTH:
        if a <= b + 1 <= z: wid[s0:s1] = w
gain = np.ones(Ntot)
for b in range(TOTAL):
    s0, s1 = int(bs(b)), int(bs(b + 1))
    cur = 20 * np.log10(np.sqrt(np.mean(mono[s0:s1] ** 2)) + 1e-9)
    gain[s0:s1] = 10 ** ((tgt[s0] - cur) / 20)
# smooth transitions (~60 ms) so drops still hit hard
sm = int(0.06 * SR); k = np.ones(sm) / sm
gain = np.convolve(gain, k, 'same'); wid = np.convolve(wid, k, 'same')
mid = (st[:, 0] + st[:, 1]) / 2; side = (st[:, 0] - st[:, 1]) / 2 * wid
st = np.stack([mid + side, mid - side], 1) * gain[:, None]
# verses and builds get a darker top end; choruses open up
dark = lp(st.T, 11000).T
openness = np.convolve(np.clip((wid - 0.55) / 0.6, 0, 1), k, 'same')[:, None]
st = st * openness + dark * (1 - openness)
st = np.stack([tape(st[:, 0], 1.3), tape(st[:, 1], 1.3)], 1)
st = st + 0.85 * hp(st.T, 5500).T + 0.3 * bp(st.T, 1200, 4000).T   # air + presence (v9: more, per Captain)
st *= 0.95 / np.abs(st).max()
st = np.tanh(st * 1.25) / np.tanh(1.25)
out = st * (0.95 / np.abs(st).max())
# bar 80 beat 4: kill everything, tails included
k0, k1 = int(at(92, 3)), int(bs(93))
out[k0:k1] = 0
# tape-stop on the last beat of bar 68
out = tape_stop(out, at(75, 3), BEAT * 0.5)
out = out[:int(TOTAL * BAR)]
out[-64:] *= np.linspace(1, 0, 64)[:, None]
out = post_master(out)
# v9: the extra air costs peak headroom; win the loudness back with a soft clip instead of turning the track down
_g = 10 ** ((-11.9 - 20 * np.log10(np.sqrt(np.mean(out.mean(1) ** 2)))) / 20)
out = np.tanh(out * _g / 0.9) * 0.9
out *= 10 ** ((-11.9 - 20 * np.log10(np.sqrt(np.mean(out.mean(1) ** 2)))) / 20)
out = np.clip(out, -0.99, 0.99)
name = sys.argv[1] if len(sys.argv) > 1 else 'context_window_v10'
sf.write(f'/home/claude/band/v5/{name}.wav', out, SR)
print('wrote', name, round(len(out) / SR, 1), 'sec')
