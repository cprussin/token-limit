"""TOKEN LIMIT - "Context Window" v3.
Song/structure: ChatGPT. Engine/production: Claude. Map agreed between both, bars 1-indexed in comments."""
import sys, numpy as np, soundfile as sf
import sys; sys.path.insert(0, '/home/claude/band')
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


import json
AUD_BARS = 8
NA = int(AUD_BARS * BAR + 2 * SR)
def reset():
    for k in T: T[k][:] = 0
    BASS_NOTES.clear(); GHOSTS.clear(); ACID.clear()

def play_hook_lyrics(notes16, words, gain=1.0):
    for rep in range(4):
        for (o, l, m), w in zip(notes16, words):
            t = bs(rep * 2) + o * S16
            place(T['voxc'], vox_note(w, int(m), max(l, 1) / 4 * 0.98), t, 0.95 * gain)
            place(T['lead'], lead_note(int(m), l / 4), t, 0.45 * gain)

def play_hook(notes16, gain=1.0):
    """notes16: [(onset16, len16, midi)] over 2 bars; played 4x across 8 bars on lead synth + 'hear' chop double"""
    for rep in range(4):
        for o, l, m in notes16:
            t = bs(rep * 2) + o * S16
            place(T['lead'], lead_note(int(m), l / 4), t, 0.75 * gain)
            place(T['hookchop'], chop('hear', int(m) + 12, min(l, 2)), t, 0.6 * gain)

def render(name, notes16, words=None):
    reset()
    groove(0, AUD_BARS, level=2); bassline(0, AUD_BARS, chorus=True)
    pads(0, AUD_BARS, 0.8); ep_comp(0, AUD_BARS, 0.4); riff(0, AUD_BARS, gain=0.45)
    place(T['perc'], CRASH, 0, 0.4)
    play_hook_lyrics(notes16, words) if words else play_hook(notes16)
    bl = mono_synth([n for n in BASS_NOTES], NA, BEAT, base=140, env_amt=1800, decay=0.09, q=3.2, glide=0.045, sub=0.6, drive=1.6)
    sub = lp(bl, 110); b2 = np.tanh(2.6 * hp(bl, 110))
    for g in GHOSTS: place(T['bass2'][:NA], mute() * 1.4, g * BEAT, 0.5)
    seg = {k: T[k][:NA].copy() for k in T}
    seg['sub'] += sub; seg['bass2'] += b2
    kon = np.convolve(np.abs(seg['kick']) > 0.05, np.ones(int(BEAT)), 'same') > 0
    sc = np.where(kon, sidechain_env(NA, BEAT, depth=0.8, release=0.25), 1.0)
    for k in ('sub', 'bass2', 'riff', 'ep'): seg[k] *= 0.25 + 0.75 * sc
    seg['pad'] *= 0.35 + 0.65 * sc
    n_ = lambda x: x / (np.abs(x).max() + 1e-9)
    dl = 0.75 * 60 / BPM
    bus = {'kick': (n_(seg['kick']), .85, 0), 'clap': (reverb(n_(seg['clap']), 1, .2), .36, 0),
           'snare': (n_(seg['snare']), .4, 0), 'hat': (n_(seg['hat']), .34, .25), 'perc': (reverb(n_(seg['perc']), .9, .15), .4, -.2),
           'sub': (n_(seg['sub']), .38, 0), 'bass2': (n_(seg['bass2']), .32, 0), 'riff': (chorus(n_(seg['riff']), mix=.3), .26, .15),
           'pad': (reverb(chorus(n_(seg['pad'])), 2.2, .3), .26, 0), 'ep': (reverb(chorus(n_(seg['ep']), mix=.4), 1.6, .22), .28, -.1),
           'lead': (delay(n_(seg['lead']), dl, .28, .16), .5, .08), 'hookchop': (reverb(delay(n_(seg['hookchop']), dl, .22, .14), 1.2, .12), .42, -.08),
           'voxc': (reverb(n_(seg['voxc']), 0.8, .1), .6, 0)}
    L = np.zeros(NA); R = np.zeros(NA)
    for k, (x, g, p) in bus.items(): L += x * g * (1 - p); R += x * g * (1 + p)
    st = np.stack([L, R], 1); st /= np.abs(st).max()
    st = bus_comp(st, thresh=0.55, ratio=2.0)
    st = np.stack([tape(st[:, 0], 1.3), tape(st[:, 1], 1.3)], 1)
    st = st + 0.55 * hp(st.T, 5500).T + 0.25 * bp(st.T, 1200, 4000).T
    st = np.tanh(st / np.abs(st).max() * 1.25) / np.tanh(1.25)
    st = st[:int(AUD_BARS * BAR)] * 0.95 / np.abs(st).max()
    st[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))[:, None]
    sf.write(f'/home/claude/band/v5/aud/{name}.wav', st, SR)
    print('rendered', name)

if __name__ == '__main__':
    import os; os.makedirs('/home/claude/band/v5/aud', exist_ok=True)
    hooks = json.load(open(sys.argv[1]))
    for h in hooks: render(h['name'], h['notes'], h.get('words'))
