# v10 on top of v8 (specs/plunder_v10.md), agreed with ChatGPT after Captain's v9 notes:
#  - tagline at normal level over a full stop (all music cut under it), back-timed so "control" lands on 33 1 / 77 1
#  - no full-band silence mid-chorus (1:41 read as the song breaking); 52 is a kick skip + short pickup instead
#  - light no-sub double kicks in most drop phrases, a few in choruses; next downbeat accented
#  - a programmed breakbeat (engine one-shots only, resampled): chorus 2nd halves, 60 3-4 fill, owns the final drop's snare/tops
# exec'd by songs/song_v10.py right after plunder_v8.py. Bars in comments are 1-indexed; code is 0-indexed.
for k in ('hardk', 'tag', 'hi', 'brk'): T[k] = np.zeros(N)

# ---------- the tagline ----------
_cc = clip('computers_are_in_control', 0.70, 2.44)
_cs = int((1.70 - 0.70) * SR)
TAG = np.concatenate([fade(_cc[:_cs], 0.004, 0.012), fade(_cc[int((2.10 - 0.70) * SR):], 0.006, 0.03)])   # "computers now have" + "control"
TAG_LEN = len(TAG)
SYL = {'com': clip('computers_are_in_control', 0.72, 0.90), 'pu': clip('computers_are_in_control', 0.90, 1.04),
       'ters': clip('computers_are_in_control', 1.04, 1.24), 'con': clip('computers_are_in_control', 2.10, 2.25),
       'trol': clip('computers_are_in_control', 2.25, 2.44)}
W.update({'con': ('computers_are_in_control', 2.10, 2.25), 'ctrl2': ('computers_are_in_control', 2.25, 2.44)})
TAG_PAYOFF = (32, 76)                                 # the bars the line lands on (33 1, 77 1); bar 4 keeps v8's radio collage
TAGS = [int(bs(b)) - TAG_LEN for b in TAG_PAYOFF]

# ---------- hard kick / light kick ----------
HK = np.tanh(1.6 * _mix(_load(f'{_DS}/hardkick/VEC1 BD Distortion 39.wav') * 0.9, _load(f'{_DS}/clubkick/3.wav') * 0.8))
def sub_thump(n=int(0.5 * SR)):
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-t * 18)) / SR) * np.exp(-t * 5)
SUBT = sub_thump()
def hard(b, beat=0, crash_on=True):
    s = at(b, beat)
    place(T['hardk'], HK, s, 1.0); place(T['hardk'], SUBT, s, 0.8); place(T['clap'], CLAP, s, 0.6)
    if crash_on: place(T['hi'], CRASH, s, 0.5)
LK = fade(hp(HK, 90)[:int(0.09 * SR)], 0.001, 0.03)  # the extra kick: short, light, no sub tail
def accent(b): place(T['hardk'], HK, bs(b), 0.6)     # the downbeat after a double, harder than the grid

LOW = ('kick', 'sub', 'bass2', 'nasab', 'midbass', 'quack')
DRUMS = ('kick', 'snare', 'clap', 'hat', 'perc', 'nasad')
def hole(b, beat0, beat1, keys=LOW):
    zero(keys, b, b, beat0, beat1)
    zero(('kick',), b, b, beat0, beat1)

# 1. 24 4: reverse-crash suck-in, hard kick at 25
hole(23, 3, 4); place(T['hi'], REV[-int(BEAT):], at(23, 3), 0.7); hard(24)

# builds
def riser_hi(b0):
    n = int(4 * BAR); x = sweep_lp(rng.standard_normal(n), 300, 12000) * np.linspace(0, 1, n) ** 2
    place(T['hi'], x, bs(b0), 0.35)
def snare_build(b0):
    """25-28: the snare build. 8ths -> 16ths -> 32nds, killed before 28 4& so "go" throws the drop"""
    for b, step in ((b0, 0.5), (b0 + 1, 0.5), (b0 + 2, 0.25)):
        for k in range(int(4 / step)): place(T['snare'], SNARE, at(b, k * step), 0.18 + 0.05 * (b - b0) + 0.01 * k)
    for k in range(28): place(T['snare'], SNARE, at(b0 + 3, k * 0.125), 0.3 + 0.012 * k)
    riser_hi(b0)
def control_build(b0):
    """81-84: the "con-trol" build. Pitched stutter accelerates and rises; snare at 8ths; cut before 84 4&"""
    for b in range(b0, b0 + 4):
        for k in range(8): place(T['snare'], SNARE, at(b, k * 0.5), 0.15 + 0.03 * (b - b0))
    k = 0
    for b, step, end in ((b0, 0.5, 4), (b0 + 1, 0.5, 4), (b0 + 2, 0.25, 4), (b0 + 3, 0.125, 3.5)):
        pos = 0.0
        while pos < end - 1e-6:
            syl = 'con' if k % 2 == 0 else 'ctrl2'
            place(T['nasav'], pchop(syl, 61 + min(k // 3, 16), 1 if step >= 0.25 else 0.5), at(b, pos), 0.45 + min(k, 40) * 0.008)
            pos += step; k += 1
    riser_hi(b0)
snare_build(24)
# 2. 28 4: kick and sub out, "go" exposed at 4&, 29 1 hardest kick, NO crash
hole(27, 3, 4); zero(('snare',), 27, 27, 3, 4)
place(T['nasav'], pchop('go', 73, 2), at(27, 3.5), 0.9)
place(T['perc'], -CRASH, bs(28), 0.45); place(T['perc'], -REV, bs(28) - len(REV), 0.3)
hard(28, crash_on=False)
# 3. 32 -> 33: the tagline stop (post_master), hard kick + ride on 33 1. 4. 36 4a: single kick and a late rim
hard(32)
zero(('kick',), 35, 35, 3.25, 4); place(T['perc'], RIM, at(35, 3.75), 0.6)
# 5. 44 3-4: half-bar snare roll into the pre
for k in range(8): place(T['snare'], SNARE, at(43, 2 + k * 0.25), 0.2 + 0.07 * k)
hard(44)
# 6. 52: vocal and hats keep going, kick skips 4, short kick at 4a, hard 53 1 (replaces v9's full-band silence)
zero(('kick',), 51, 51, 3, 4); place(T['hardk'], LK, at(51, 3.75), 0.8); hard(52, crash_on=False)
# 7. 60 3-4: the break takes the last half-bar (below), hard 61
zero(DRUMS, 59, 59, 2, 4); zero(LOW + ('nasapad', 'fb'), 59, 59, 3, 4); hard(60)
# 8. 80: drum stop-time, kick on 1; con-trol build 81-84, hole at 84 4, hard 85 with no crash
zero(DRUMS, 79, 80); hard(79, crash_on=False); hard(80)
control_build(80); hole(83, 3, 4); zero(('snare',), 83, 83, 3, 4)
hard(84, crash_on=False); place(T['perc'], -CRASH, bs(84), 0.45); place(T['perc'], -REV, bs(84) - len(REV), 0.3)
# 9. 88 4: "com-pu-ters" over no kick or sub, 89 1 kick
hole(87, 3, 4)
for pos, syl in ((3.25, 'com'), (3.5, 'pu'), (3.75, 'ters')): place(T['tag'], fade(SYL[syl], 0.002, 0.01), at(87, pos), 0.9)
hard(88)
for b in (29, 61, 85):                                # com-pu-ters pickups, con-trol on the downbeat
    for pos, syl in ((3.25, 'com'), (3.5, 'pu'), (3.75, 'ters')): place(T['tag'], fade(SYL[syl], 0.002, 0.01), at(b, pos), 0.7)
    place(T['tag'], fade(SYL['con'], 0.002, 0.01), bs(b + 1), 0.75); place(T['tag'], fade(SYL['trol'], 0.002, 0.03), at(b + 1, 0.25), 0.75)

# ---------- double kicks: late shove (4, 4a) / early trip (2, 2a) ----------
SHOVE = (20 + 2, 29, 48 + 2, 61, 88)                 # 4a, then the next downbeat accented
TRIP = (22, 33, 62, 76 + 1, 85, 90)                   # 2a
for b in SHOVE: place(T['hardk'], LK, at(b, 3.75), 0.75); accent(b + 1)
for b in TRIP: place(T['hardk'], LK, at(b, 1.75), 0.7)

# ---------- the break: programmed from engine one-shots, then resampled ----------
SN_T = hp(SNARE, 300) * 1.2                           # tighter snare
GH = fade(SN_T[:int(0.05 * SR)], 0.001, 0.02)         # ghost
BK = fade(KICK[:int(0.16 * SR)], 0.001, 0.05)
BRK_BARS = (                                          # 16 steps: kick / snare / ghost / closed hat / open hat
    dict(k=(0, 10), s=(4, 12), g=(7, 9, 15), h=(0, 2, 4, 6, 8, 10, 12), o=(14,)),
    dict(k=(0, 3, 10, 11), s=(4, 12), g=(6, 9, 14), h=(0, 2, 4, 6, 8, 12), o=(10, 15)),
)
def break_bar(pat, low=True):
    n = int(BAR + 0.3 * SR); x = np.zeros(n); sw = S16 * 0.12
    st = lambda i: i * S16 + (sw if i % 2 else 0)
    if low:
        for i in pat['k']: place(x, BK, st(i), 0.9)
    for i in pat['s']: place(x, SN_T, st(i), 0.8)
    for i in pat['g']: place(x, GH, st(i), 0.3)
    for i in pat['h']: place(x, HAT_C, st(i), 0.45 if i % 4 == 0 else 0.3)
    for i in pat['o']: place(x, HAT_O, st(i), 0.35)
    x = np.tanh(2.2 * x) / np.tanh(2.2)                                    # bus crush, like it was sampled off a record
    x = np.round(x * 2048) / 2048                                         # 12-bit
    room = np.convolve(x, rng.standard_normal(int(0.08 * SR)) * np.exp(-np.arange(int(0.08 * SR)) / SR * 60) * 0.04, 'full')[:n]
    x = bp(x + room, 60, 9000)
    return x + 0.7 * hp(x, 6000)                                          # keep the top end Captain asked for in v8
BRK = [break_bar(p) for p in BRK_BARS]
BRK_HI = [hp(break_bar(p, low=False), 600) for p in BRK_BARS]
# choruses, second four bars: high-passed break replaces hats + shaker (chorus 1 runs into the snare build, so 2 bars)
for b0, nb in ((24, 2), (52, 4)):
    zero(('hat',), b0, b0 + nb - 1, 0, 4)
    for i in range(nb): place(T['brk'], BRK_HI[i % 2], bs(b0 + i), 1.0)
# 60 3-4: full-range break takes the half-bar
place(T['brk'], BRK[1][int(2 * BEAT):int(4 * BEAT)], at(59, 2), 1.0)
# final drop: the break owns snare and tops; its kicks sit between the club kicks
FD_BRK = dict(k=(3, 10, 14), s=(4, 12), g=(7, 9, 15), h=(0, 2, 4, 6, 8, 10, 12), o=(14,))
FD = [break_bar(FD_BRK), break_bar(dict(BRK_BARS[1], k=(3, 6, 11)))]
zero(('snare', 'hat'), 84, 91, 0, 4)
for b in range(84, 92):
    if b == 87: place(T['brk'], FD[1][:int(3 * BEAT)], bs(b), 1.0); continue   # 88 4 stays a hole
    place(T['brk'], FD[b % 2], bs(b), 1.0)

# ---------- highs with a rhythm ----------
RIDE = _load(f'{_DS}/cr/RIDED4.wav') * 0.8
OH = _load(f'{_DS}/808oh/OH50.WAV')
for b0 in (20, 48, 76):                                            # choruses: open hats on the first four bars only now
    for rep in range(2):
        b = b0 + rep * 2
        for beat in (1.5, 3.5): place(T['hi'], OH, at(b, beat), 0.35)
        place(T['hi'], OH, at(b + 1, 1.5), 0.35)
for b0, b1 in ((32, 36), (60, 64)):                                 # ride from 33 (enters on the tag's return), drop 2b
    for b in range(b0, b1):
        for k in range(8): place(T['hi'], RIDE, at(b, k * 0.5), 0.28 if k % 2 == 0 else 0.18)
for b in range(84, 92):                                            # final drop: bright panned "s" shaker in the gaps
    for pos in (0.25, 1.25, 2.25, 3.25):
        place(T['hi'], S_HAT, at(b, pos), 0.4)
for b0, nb in ((20, 4), (48, 4), (76, 4), (28, 8), (56, 8), (8, 8), (36, 8)):   # quiet 16th shaker where the break isn't
    for b in range(b0, b0 + nb):
        for k in range(16): place(T['hi'], SHK, at(b, k * 0.25), 0.09 if k % 2 else 0.05)
for b in (8, 16, 36, 44, 72):
    place(T['hi'], CRASH, bs(b), 0.35)

# ---------- master hooks ----------
def post_master(out):
    # tagline: everything stops for it, voice at normal level, music back on the payoff downbeat
    for s, b in zip(TAGS, TAG_PAYOFF):
        e = int(bs(b)); f = int(0.01 * SR)
        ref = np.sqrt(np.mean(out[s - int(BAR):s] ** 2)) + 1e-4
        out[s - f:s] *= np.linspace(1, 0, f)[:, None]; out[s:e] = 0
        t = hp(TAG, 120); t = t / np.sqrt(np.mean(t ** 2)) * ref * 0.95
        out[s:e] += t[:e - s, None]
    # 93 4&: the dry "Roger", fit into the last two sixteenths, hard cut (v8)
    r = word('roger'); r = librosa.effects.time_stretch(r, rate=len(r) / (2 * S16))[:int(2 * S16)]
    r = fade(r, 0.002, 0.002) / np.abs(r).max() * 0.5
    s = int(at(92, 3.5)); e = min(len(out), s + len(r)); out[s:e] += r[:e - s, None]; out[e:] = 0
    return out
