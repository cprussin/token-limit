# v9 on top of v8 (specs/plunder_v9.md), agreed with ChatGPT after Captain's v8 notes:
#  - "computers now have control" is the tagline: dry, loud, music ducked under it (bar 4, bar 76)
#  - dropped beats with a HARD kick after, a different kind of hole in every phrase, builds into drops 1 and 3
#  - highs with a rhythm: open hats, ride, shakers, crashes on section downbeats
# exec'd by songs/song_v9.py right after plunder_v8.py. Bars in comments are 1-indexed; code is 0-indexed.
for k in ('hardk', 'tag', 'hi'): T[k] = np.zeros(N)

# ---------- the tagline ----------
_cc = clip('computers_are_in_control', 0.70, 2.44)
_cs = int((1.70 - 0.70) * SR)
TAG = np.concatenate([fade(_cc[:_cs], 0.004, 0.012), fade(_cc[int((2.10 - 0.70) * SR):], 0.006, 0.03)])   # "computers now have" + "control"
TAG_LEN = len(TAG)
SYL = {'com': clip('computers_are_in_control', 0.72, 0.90), 'pu': clip('computers_are_in_control', 0.90, 1.04),
       'ters': clip('computers_are_in_control', 1.04, 1.24), 'con': clip('computers_are_in_control', 2.10, 2.25),
       'trol': clip('computers_are_in_control', 2.25, 2.44)}
W.update({'con': ('computers_are_in_control', 2.10, 2.25), 'ctrl2': ('computers_are_in_control', 2.25, 2.44)})

def tag_at(b, beat): return int(at(b, beat))
TAGS = [tag_at(3, 0), tag_at(75, 1)]                 # bar 4 (cold open, replaces the radio version), 76 2-4 (replaces Houston)
_raw.pop(('computers_are_in_control', 0.40, 2.45), None)
T['nasafx'][int(bs(3)):int(bs(4))] = 0                # the old radio line at bar 4 goes
for s in TAGS:                                        # pull the competing riff / chops for the whole line
    for k in ('riff', 'hookchop', 'chop', 'lead', 'nasav', 'acid'): T[k][s:s + TAG_LEN] *= 0.15

# ---------- hard kick ----------
HK = np.tanh(1.6 * _mix(_load(f'{_DS}/hardkick/VEC1 BD Distortion 39.wav') * 0.9, _load(f'{_DS}/clubkick/3.wav') * 0.8))
def sub_thump(n=int(0.5 * SR)):
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-t * 18)) / SR) * np.exp(-t * 5)
SUBT = sub_thump()
def hard(b, beat=0, crash_on=True):
    s = at(b, beat)
    place(T['hardk'], HK, s, 1.0); place(T['hardk'], SUBT, s, 0.8); place(T['clap'], CLAP, s, 0.6)
    if crash_on: place(T['hi'], CRASH, s, 0.5)

LOW = ('kick', 'sub', 'bass2', 'nasab', 'midbass', 'quack')
DRUMS = ('kick', 'snare', 'clap', 'hat', 'perc', 'nasad')
def hole(b, beat0, beat1, keys=LOW):
    zero(keys, b, b, beat0, beat1)
    zero(('kick',), b, b, beat0, beat1)

# 1. 24 4: reverse-crash suck-in, hard kick at 25
hole(23, 3, 4); place(T['hi'], REV[-int(BEAT):], at(23, 3), 0.7); hard(24)

# BUILD into drop 1 (25-28): snare roll 8ths -> 16ths -> 32nds, rising "con-trol" stutter, noise riser, then the hole at 28 4
def build(b0, end_hole=True):
    for b, step in ((b0, 0.5), (b0 + 1, 0.5), (b0 + 2, 0.25)):
        for k in range(int(4 / step)): place(T['snare'], SNARE, at(b, k * step), 0.18 + 0.05 * (b - b0) + 0.01 * k)
    for k in range(24): place(T['snare'], SNARE, at(b0 + 3, k * 0.125), 0.3 + 0.012 * k)
    for k in range(12):                                                   # "con-con-con..." rising a semitone a step, bar 4 beats 1-3
        m = 61 + k
        place(T['nasav'], pchop('con', m, 1), at(b0 + 3, k * 0.25), 0.55 + 0.03 * k)
    n = int(4 * BAR); x = sweep_lp(rng.standard_normal(n), 300, 12000) * np.linspace(0, 1, n) ** 2
    place(T['hi'], x, bs(b0), 0.35)
build(24)
# 2. 28 4: kick and sub out, "go" exposed at 4&, 29 1 hardest kick with sub accent, NO crash
hole(27, 3, 4); zero(('snare',), 27, 27, 3, 4)
place(T['nasav'], pchop('go', 73, 2), at(27, 3.5), 0.9)
place(T['perc'], -CRASH, bs(28), 0.45); place(T['perc'], -REV, bs(28) - len(REV), 0.3)   # cancel v6's crash on 29
hard(28, crash_on=False)
# 3. 32 4 / 32 4&: double kick; 4. 36 4a: single kick and a late rim
place(T['hardk'], HK, at(31, 3.5), 0.85)
zero(('kick',), 35, 35, 3.25, 4); place(T['perc'], RIM, at(35, 3.75), 0.6)
# 5. 44 3-4: half-bar snare roll into the pre
for k in range(8): place(T['snare'], SNARE, at(43, 2 + k * 0.25), 0.2 + 0.07 * k)
hard(44)
# 6. 52 4: a full-band beat of silence (post_master), hard kick at 53
hard(52)
# 7. 60 4: half-time drums cut, "read" chord gated shut, four-on-the-floor snaps back at 61
zero(DRUMS + LOW + ('nasapad', 'fb'), 59, 59, 3, 4); hard(60)
# 8. 80: stop-time bar, kick only on 1; then BUILD into drop 3 (81-84), hole at 84 4, hard 85
zero(DRUMS + LOW, 79, 80); hard(79, crash_on=False); hard(80)
build(80); hole(83, 3, 4); zero(('snare',), 83, 83, 3, 4); hard(84)
# 9. 88 4: "com-pu-ters" over no kick or sub, 89 1 kick + "control" bass
hole(87, 3, 4)
for pos, syl in ((3.25, 'com'), (3.5, 'pu'), (3.75, 'ters')): place(T['tag'], fade(SYL[syl], 0.002, 0.01), at(87, pos), 0.9)
hard(88)
# com-pu-ters pickups into the other drop phrases (kick stays), con-trol on the downbeat
for b in (29, 61, 85):
    for pos, syl in ((3.25, 'com'), (3.5, 'pu'), (3.75, 'ters')): place(T['tag'], fade(SYL[syl], 0.002, 0.01), at(b, pos), 0.7)
    place(T['tag'], fade(SYL['con'], 0.002, 0.01), bs(b + 1), 0.75); place(T['tag'], fade(SYL['trol'], 0.002, 0.03), at(b + 1, 0.25), 0.75)

# ---------- highs with a rhythm ----------
RIDE = _load(f'{_DS}/cr/RIDED4.wav') * 0.8
OH = _load(f'{_DS}/808oh/OH50.WAV')
for b0 in (20, 48, 76):                                            # choruses: open hats 2& and 4& on bar 1, 2& only on bar 2
    for rep in range(4):
        b = b0 + rep * 2
        for beat in (1.5, 3.5): place(T['hi'], OH, at(b, beat), 0.35)
        place(T['hi'], OH, at(b + 1, 1.5), 0.35)
for b0, b1 in ((32, 36), (60, 64), (84, 92)):                       # ride from bar 33 (halfway through drop 1), drop 2b, final drop
    for b in range(b0, b1):
        if b in (59, 79, 87): continue
        for k in range(8): place(T['hi'], RIDE, at(b, k * 0.5), 0.28 if k % 2 == 0 else 0.18)
for b in range(84, 92):                                            # final drop: bright panned "s" shaker in the lead's gaps
    for pos in (0.25, 1.25, 2.25, 3.25):
        place(T['hi'], S_HAT, at(b, pos), 0.4)
for b0, nb in ((20, 16), (48, 16), (76, 16), (8, 8), (36, 8)):       # quiet 16th shaker everywhere the groove runs
    for b in range(b0, b0 + nb):
        for k in range(16): place(T['hi'], SHK, at(b, k * 0.25), 0.09 if k % 2 else 0.05)
for b in (8, 16, 36, 44, 72):                                    # crash on the section downbeats v6 didn't mark
    place(T['hi'], CRASH, bs(b), 0.35)

# ---------- master hooks ----------
def post_master(out):
    # tagline: music ducked ~7 dB while it speaks, back right after the "l" in "control"
    for s in TAGS:
        e = s + TAG_LEN; r = int(0.03 * SR)
        env = np.ones(len(out)); env[s:e] = 0.45; env[s - r:s] = np.linspace(1, 0.45, r); env[e:e + r] = np.linspace(0.45, 1, r)
        out *= env[:, None]
        ref = np.sqrt(np.mean(out[s - int(BAR):s] ** 2)) + 1e-4
        t = TAG / np.sqrt(np.mean(TAG ** 2)) * ref * 1.9
        t = hp(t, 120); out[s:e] += np.tanh(t[:e - s] / 0.8)[:, None] * 0.8
    # 52 4: full-band beat of silence
    s, e = int(at(51, 3)), int(bs(52)); f = int(0.008 * SR)
    out[s:s + f] *= np.linspace(1, 0, f)[:, None]; out[s + f:e] = 0
    # 93 4&: the dry "Roger", fit into the last two sixteenths, hard cut (v8)
    r = word('roger'); r = librosa.effects.time_stretch(r, rate=len(r) / (2 * S16))[:int(2 * S16)]
    r = fade(r, 0.002, 0.002) / np.abs(r).max() * 0.5
    s = int(at(92, 3.5)); e = min(len(out), s + len(r)); out[s:e] += r[:e - s, None]; out[e:] = 0
    return out
