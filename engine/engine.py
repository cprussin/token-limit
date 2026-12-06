"""Token Limit render engine: numpy synths, drums, channel vocoder, mixdown."""
import numpy as np, subprocess, tempfile, os, soundfile as sf
from scipy import signal

SR = 44100
NOTE = {'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,'F#':6,'Gb':6,'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11}

def midi(n):
    if isinstance(n, (int, float)): return n
    name, octv = (n[:-1], int(n[-1])) if n[-1].isdigit() else (n, 4)
    return 12 * (octv + 1) + NOTE[name]

def hz(n): return 440.0 * 2 ** ((midi(n) - 69) / 12)

rng = np.random.default_rng(7)

# ---------- oscillators ----------
def saw(f, n, phase=0.0):
    """polyBLEP band-limited saw, vectorized. phase in radians for API compat."""
    dt = f / SR
    p = (np.arange(n) * dt + phase / (2 * np.pi)) % 1.0
    y = 2 * p - 1
    m = p < dt; t = p[m] / dt; y[m] -= t + t - t * t - 1
    m = p > 1 - dt; t = (p[m] - 1) / dt; y[m] -= t * t + t + t + 1
    return y

def square(f, n):
    return saw(f, n) - saw(f, n, phase=np.pi)

def supersaw(f, n, voices=7, detune=0.18):
    out = np.zeros(n)
    for i in range(voices):
        d = (i - (voices - 1) / 2) / ((voices - 1) / 2) * detune
        out += saw(f * 2 ** (d / 12), n, phase=rng.uniform(0, 2 * np.pi))
    return out / np.sqrt(voices)

def sine(f, n): return np.sin(2 * np.pi * f * np.arange(n) / SR)

def adsr(n, a=0.005, d=0.1, s=0.7, r=0.05):
    a, d, r = int(a * SR), int(d * SR), int(r * SR)
    env = np.full(n, s, dtype=float)
    a = min(a, n); env[:a] = np.linspace(0, 1, a, endpoint=False)
    d2 = min(d, max(0, n - a)); env[a:a + d2] = np.linspace(1, s, d2, endpoint=False)
    r = min(r, n); env[n - r:] *= np.linspace(1, 0, r)
    return env

def lp(x, fc, q=0.707):
    b, a = signal.iirfilter(2, min(fc, SR * 0.45) / (SR / 2), btype='low', ftype='butter')
    return signal.lfilter(b, a, x)

def hp(x, fc):
    b, a = signal.butter(2, fc / (SR / 2), btype='high')
    return signal.lfilter(b, a, x)

def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo / (SR / 2), min(hi, SR * 0.45) / (SR / 2)], btype='band', output='sos')
    return signal.sosfilt(sos, x)

def sweep_lp(x, f0, f1, block=256):
    """Time-varying lowpass: cutoff moves exponentially f0->f1 across x."""
    out = np.zeros_like(x); zi = None
    nb = int(np.ceil(len(x) / block))
    for i in range(nb):
        fc = f0 * (f1 / f0) ** (i / max(1, nb - 1))
        sos = signal.butter(2, min(fc, SR * 0.45) / (SR / 2), btype='low', output='sos')
        if zi is None: zi = signal.sosfilt_zi(sos) * 0
        seg = x[i * block:(i + 1) * block]
        out[i * block:i * block + len(seg)], zi = signal.sosfilt(sos, seg, zi=zi)
    return out

# ---------- drums ----------
def kick(n=int(0.45 * SR)):
    t = np.arange(n) / SR
    f = 48 + 110 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 6.5)
    click = rng.standard_normal(n) * np.exp(-t * 400) * 0.25
    return np.tanh(1.6 * (body + click))

def clap(n=int(0.3 * SR)):
    t = np.arange(n) / SR
    noise = bp(rng.standard_normal(n), 900, 4200)
    env = np.zeros(n)
    for off in (0, 0.011, 0.022):
        o = int(off * SR); env[o:] += np.exp(-(t[:n - o]) * 70) * 0.6
    env += np.exp(-t * 14) * 0.5
    return noise * env

def hat(open_=False):
    n = int((0.28 if open_ else 0.06) * SR)
    t = np.arange(n) / SR
    x = hp(rng.standard_normal(n), 7500)
    return x * np.exp(-t * (11 if open_ else 70))

# ---------- vocoder ----------
def espeak(text, speed=150, pitch=40, voice='en-us'):
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f: path = f.name
    subprocess.run(['espeak-ng', '-v', voice, '-s', str(speed), '-p', str(pitch), '-w', path, text], check=True)
    x, sr = sf.read(path); os.unlink(path)
    if x.ndim > 1: x = x.mean(1)
    x = signal.resample_poly(x, SR, sr)
    # trim silence
    idx = np.where(np.abs(x) > 0.02 * np.abs(x).max())[0]
    return x[idx[0]:idx[-1] + 1] if len(idx) else x

def fit(x, n):
    """Time-stretch speech to n samples (resample: crude but robot-appropriate)."""
    if len(x) == 0: return np.zeros(n)
    y = signal.resample(x, n) if abs(len(x) - n) > 10 else np.pad(x, (0, max(0, n - len(x))))[:n]
    return y

BANDS = np.geomspace(120, 7000, 21)
def vocode(mod, carrier):
    out = np.zeros(len(mod))
    env_b, env_a = signal.butter(2, 60 / (SR / 2))
    for lo, hi in zip(BANDS[:-1], BANDS[1:]):
        m = bp(mod, lo, hi); c = bp(carrier, lo, hi)
        env = signal.lfilter(env_b, env_a, np.abs(m))
        out += c * env
    # add a touch of unvoiced sibilance from the modulator
    out += hp(mod, 5000) * 0.25
    return out / (np.abs(out).max() + 1e-9)

# ---------- mix utils ----------
def place(buf, x, start, gain=1.0):
    s = int(start)
    if s >= len(buf): return
    e = min(len(buf), s + len(x))
    buf[s:e] += x[:e - s] * gain

def sidechain_env(n, beat_samples, depth=0.75, release=0.22, offsets=None):
    env = np.ones(n)
    t = np.arange(int(beat_samples)) / SR
    shape = 1 - depth * np.exp(-t / (release / 3))
    for k in range(int(n // beat_samples) + 1):
        s = int(k * beat_samples)
        e = min(n, s + len(shape)); env[s:e] = np.minimum(env[s:e], shape[:e - s])
    return env

def reverb(x, decay=1.8, mix=0.25, predelay=0.02):
    n = int(decay * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 6.9 / decay)
    ir = lp(ir, 6000)
    ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
    wet = signal.fftconvolve(x, ir)[:len(x)]
    wet /= (np.abs(wet).max() + 1e-9)
    return x * (1 - mix) + wet * mix * np.abs(x).max()

def delay(x, time_s, fb=0.35, mix=0.25):
    d = int(time_s * SR); y = x.copy()
    for k in range(1, 6):
        place(y, x * (fb ** k) * mix, d * k)
    return y

def master(L, R):
    st = np.stack([L, R], 1)
    st = hp(st.T, 25).T
    st /= np.abs(st).max() + 1e-9
    st = np.tanh(st * 1.8) / np.tanh(1.8)  # glue + soft clip
    st *= 0.95 / np.abs(st).max()
    return st

# ---------- v3 additions ----------
def karplus(f, n, decay=0.996, bright=0.5, seed=None):
    """Karplus-Strong plucked string, vectorized per period."""
    P = max(2, int(round(SR / f)))
    r = np.random.default_rng(seed)
    buf = r.uniform(-1, 1, P)
    buf = lp(buf, 1500 + 8000 * bright)
    out = np.zeros(n + P)
    out[:P] = buf
    for s in range(P, n + P, P):
        prev = out[s - P:s]
        nxt = 0.5 * (prev + np.roll(prev, 1)) * decay
        e = min(s + P, n + P)
        out[s:e] = nxt[:e - s]
    return out[:n]

def triangle(f, n):
    p = (np.arange(n) * f / SR) % 1.0
    return 4 * np.abs(p - 0.5) - 1

def fm_bell(f, n, idx=3.0):
    t = np.arange(n) / SR
    mod = np.sin(2 * np.pi * f * 3.5 * t) * idx * np.exp(-t * 6)
    return np.sin(2 * np.pi * f * t + mod) * np.exp(-t * 3.5)

def chorus(x, depth_ms=3.5, base_ms=9.0, rate=0.6, mix=0.5, phase=0.0):
    n = np.arange(len(x))
    d = (base_ms + depth_ms * np.sin(2 * np.pi * rate * n / SR + phase)) * SR / 1000
    y = np.interp(n - d, n, x, left=0)
    return x * (1 - mix) + y * mix

def phaser(x, rate=0.25, stages=4, fmin=300, fmax=3000, mix=0.5, block=512):
    y = x.copy(); zis = [None] * stages
    nb = int(np.ceil(len(x) / block))
    out = np.zeros_like(x)
    for i in range(nb):
        seg = x[i * block:(i + 1) * block]
        fc = fmin * (fmax / fmin) ** (0.5 + 0.5 * np.sin(2 * np.pi * rate * i * block / SR))
        tn = np.tan(np.pi * fc / SR); a = (tn - 1) / (tn + 1)
        b_, a_ = [a, 1.0], [1.0, a]
        s = seg
        for k in range(stages):
            if zis[k] is None: zis[k] = np.zeros(1)
            s, zis[k] = signal.lfilter(b_, a_, s, zi=zis[k])
        out[i * block:i * block + len(seg)] = s
    return x * (1 - mix) + out * mix

def tremolo_gate(n, step, duty=0.55):
    """hard-ish 16th gate with 3ms ramps"""
    t = np.arange(n) % int(step)
    g = (t < duty * step).astype(float)
    return signal.lfilter(*signal.butter(1, 300 / (SR / 2)), g)

def tape_stop(x, start, length):
    """slow region [start, start+length) to a halt, like a turntable losing power."""
    s, e = int(start), int(start + length)
    seg = x[s:]
    speed = np.linspace(1, 0, e - s) ** 1.3
    pos = np.cumsum(speed)
    idx = np.clip(pos, 0, len(seg) - 2)
    i0 = idx.astype(int); fr = idx - i0
    if seg.ndim == 1:
        y = seg[i0] * (1 - fr) + seg[i0 + 1] * fr
    else:
        y = seg[i0] * (1 - fr)[:, None] + seg[i0 + 1] * fr[:, None]
    x[s:e] = y
    return x

# ---------- v4: real instruments ----------
def blep_saw_varf(f_arr):
    """polyBLEP saw for a per-sample frequency array (supports glide)."""
    dt = np.maximum(f_arr / SR, 1e-6)
    p = np.cumsum(dt) % 1.0
    y = 2 * p - 1
    m = p < dt; t = p[m] / dt[m]; y[m] -= t + t - t * t - 1
    m = p > 1 - dt; t = (p[m] - 1) / dt[m]; y[m] -= t * t + t + t + 1
    return y, p

def rbj_lp(fc, q):
    w = 2 * np.pi * np.clip(fc, 20, SR * 0.45) / SR
    a = np.sin(w) / (2 * q); c = np.cos(w)
    b0 = (1 - c) / 2; b1 = 1 - c; b2 = b0
    a0 = 1 + a; a1 = -2 * c; a2 = 1 - a
    return np.array([b0, b1, b2]) / a0, np.array([1, a1 / a0, a2 / a0])

def resonant_lp(x, fc_arr, q, block=64):
    out = np.zeros_like(x); zi = np.zeros(2)
    for i in range(0, len(x), block):
        b, a = rbj_lp(fc_arr[i], q)
        seg = x[i:i + block]
        out[i:i + len(seg)], zi = signal.lfilter(b, a, seg, zi=zi)
    return out

def mono_synth(notes, n_total, beat, wave='saw', base=180, env_amt=2500, decay=0.12, q=4.0,
               glide=0.06, sub=0.0, drive=1.0, sustain_fc=0.0):
    """notes: list of (start_beat, dur_beats, midi, slide, accent). Monophonic, continuous phase.
    slide=True glides from the previous pitch and does not retrigger the envelopes (303-style)."""
    f = np.zeros(n_total); amp = np.zeros(n_total); fenv = np.zeros(n_total)
    prev_f = None; prev_end = None
    for (sb, db, m, slide, acc) in sorted(notes):
        s = int(sb * beat); e = min(n_total, int((sb + db) * beat))
        if s >= n_total or e <= s: continue
        tf = 440 * 2 ** ((m - 69) / 12)
        seg = np.full(e - s, tf)
        if slide and prev_f is not None:
            g = min(int(glide * SR), e - s)
            seg[:g] = prev_f * (tf / prev_f) ** np.linspace(0, 1, g)
        f[s:e] = seg
        t = np.arange(e - s) / SR
        a = np.ones(e - s); r = min(int(0.012 * SR), e - s); a[-r:] *= np.linspace(1, 0, r)
        if not slide:
            at = min(int(0.002 * SR), e - s); a[:at] *= np.linspace(0, 1, at)
        amp[s:e] = a * (1.0 if acc else 0.78)
        if slide and prev_end is not None and prev_end >= s - 2:
            fenv[s:e] = fenv[s - 1] * np.exp(-t / decay) if s > 0 else 0
        else:
            fenv[s:e] = np.exp(-t / decay) * (1.5 if acc else 1.0)
        prev_f, prev_end = tf, e
    f[f == 0] = 110
    osc, ph = blep_saw_varf(f)
    if wave == 'square':
        osc2, _ = blep_saw_varf(f); osc = osc - np.roll(osc2, int(SR / 220))  # cheap pulse
    if sub: osc = osc + sub * np.sin(2 * np.pi * np.cumsum(f / 2) / SR)
    fc = base + sustain_fc + env_amt * fenv
    y = resonant_lp(osc, fc, q)
    y = np.tanh(drive * y) / np.tanh(drive)
    return y * amp

def fm_epiano(f, n, vel=0.8):
    """DX7-style electric piano: 1:1 body + 14:1 tine bark, velocity-scaled index, gentle tremolo."""
    t = np.arange(n) / SR
    i1 = (1.2 + 1.6 * vel) * np.exp(-t * 2.2)
    i2 = (0.9 + 2.5 * vel) * np.exp(-t * 28)
    m1 = np.sin(2 * np.pi * f * t) * i1
    m2 = np.sin(2 * np.pi * f * 14 * t) * i2
    body = np.sin(2 * np.pi * f * t + m1 + m2)
    tine = np.sin(2 * np.pi * f * 2 * t + np.sin(2 * np.pi * f * t) * 0.6) * 0.15 * np.exp(-t * 4)
    env = np.exp(-t * 1.4) * np.clip(t / 0.002, 0, 1)
    rel = min(int(0.03 * SR), n); env[-rel:] *= np.linspace(1, 0, rel)
    return (body + tine) * env * (1 + 0.12 * np.sin(2 * np.pi * 5.2 * t))

def tape(x, drive=1.4, hiss=0.0):
    """tape-ish saturation: asymmetric soft clip + head-bump EQ + gentle HF rolloff"""
    y = np.tanh(drive * x + 0.08 * x * x) / np.tanh(drive)
    y = y + 0.18 * bp(y, 60, 140)
    return lp(y, 15000)

def bus_comp(x, thresh=0.35, ratio=3.0, att=0.01, rel=0.15):
    env = np.abs(x).max(1) if x.ndim > 1 else np.abs(x)
    b, a = signal.butter(1, 1 / (rel * SR) * 2)
    lvl = signal.lfilter(b, a, env) * 2.2
    gain = np.where(lvl > thresh, (thresh + (lvl - thresh) / ratio) / np.maximum(lvl, 1e-9), 1.0)
    return x * (gain[:, None] if x.ndim > 1 else gain)
