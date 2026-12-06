# v5 instrument rack: exec'd inside the song namespace, replaces the hand-rolled numpy sounds.
# Real samples (TidalCycles Dirt-Samples, jRhodes3d), Faust virtual-analog via DawDreamer.
import dawdreamer as daw, glob, os, re, soundfile as _sf
import engine as _eng

_DS = '/home/claude/tidalcycles/dirt-samples'
_RH = '/home/claude/sfzinstruments/jlearman.jrhodes3d/jRhodes3d-st'
_DD = daw.RenderEngine(SR, 512)
_n_proc = [0]

def _load(path, gain=1.0):
    x, sr = _sf.read(path, always_2d=True)
    x = x.mean(1)
    if sr != SR: x = signal.resample_poly(x, SR, sr)
    return x / (np.abs(x).max() + 1e-9) * gain

def _mix(*xs):
    n = max(len(x) for x in xs); return sum(np.pad(x, (0, n - len(x))) for x in xs)

def _faust_proc(code, eng=None):
    """returns (engine, processor). Each gets a fresh RenderEngine: a failed processor can't poison others."""
    last = None
    for attempt in range(8):
        _n_proc[0] += 1
        try:
            e = daw.RenderEngine(SR, 512)
            f = e.make_faust_processor(f'f{_n_proc[0]}')
            if f.set_dsp_string(code): return e, f
        except Exception as ex:
            last = ex; print('faust retry', attempt, str(ex)[:60])
    raise RuntimeError(f'faust compile failed: {last}')

# ---------------- analog filters (Faust) driving the mono bass / acid lanes ----------------
_FILT = {}
def _faust_lp(x, fc, q):
    kind = 'diode' if q >= 6 else 'moog'
    if kind == 'diode':
        body = f'x : ve.diodeLadder(max(0.0005, min(0.98, f/(ma.SR/2))), {min(q * 1.6, 16):.2f}) : *(6)'
    else:
        body = f'x : ve.moog_vcf_2bn({min(0.35 + q * 0.12, 0.95):.2f}, max(20, min(17000, f))) : *(1.6)'
    code = 'import("stdfaust.lib");\nprocess = \\(x,f).(' + body + ') <: _,_;'
    out = np.zeros(len(x))
    CH = int(SR * 30)
    for i in range(0, len(x), CH):
        seg = np.stack([x[i:i + CH], fc[i:i + CH]]).astype(np.float32)
        _n_proc[0] += 1
        e, f = _faust_proc(code)
        p = e.make_playback_processor(f'pb{_n_proc[0]}', seg)
        e.load_graph([(p, []), (f, [p.get_name()])])
        e.render(seg.shape[1] / SR)
        a = e.get_audio()[0]
        out[i:i + len(a)] = a[:seg.shape[1]]
    return out
_eng.resonant_lp = lambda x, fc_arr, q, block=64: _faust_lp(x, np.asarray(fc_arr, float), q)

# ---------------- poly synths (Faust, MIDI-driven) ----------------
LEAD_DSP = r'''
import("stdfaust.lib");
freq = hslider("freq",440,20,20000,0.01); gain = hslider("gain",0.5,0,1,0.01); gate = button("gate");
c = 2^(8/1200);
vib = os.osc(6.8) * en.ar(0.35, 0.01, gate) * 0.004;        // delayed vibrato (Short Circuit lesson)
f = freq * (1 + vib);
oscs = os.pulsetrain(f, 0.42)*0.55 + os.sawtooth(f*c)*0.4 + os.sawtooth(f/c)*0.4
     + os.triangle(f*2) * en.asr(0.35, 1, 0.05, gate) * 0.3;  // octave-up swell on held notes
fenv = en.adsr(0.001, 0.09, 0.0, 0.05, gate);
cut = 1500 + 2500*fenv;
env = en.adsr(0.003, 0.18, 0.7, 0.06, gate);
process = oscs : ve.moog_vcf_2bn(0.45, cut) : *(env*gain*1.4) : ma.tanh <: _,_;
'''
PAD_DSP = r'''
import("stdfaust.lib");
freq = hslider("freq",440,20,20000,0.01); gain = hslider("gain",0.5,0,1,0.01); gate = button("gate");
saws = par(i, 7, os.sawtooth(freq * (1 + (i-3)*0.0028))) :> /(4);
lfo = os.osc(0.13)*0.06;
env = en.adsr(0.06, 0.4, 0.85, 0.25, gate);
process = saws : ve.oberheimLPF(0.16 + lfo + env*0.08, 1.6) : *(env*gain*2.2) <: _,_;
'''
FB_DSP = r'''
import("stdfaust.lib");
freq = hslider("freq",440,20,20000,0.01); gain = hslider("gain",0.5,0,1,0.01); gate = button("gate");
bend = 2^((-1)*exp(-18*(ba.time - ba.latch(gate, ba.time))/ma.SR)/12);
saws = par(i, 7, os.sawtooth(freq * bend * (1 + (i-3)*0.004))) :> /(3);
env = en.adsr(0.004, 0.35, 0.75, 0.12, gate);
process = saws : ve.korg35LPF(0.42 + env*0.15, 1.8) : *(env*gain*1.6) : ma.tanh <: _,_;
'''
_SYN = {}
def _poly(name, dsp, voices=8):
    if name not in _SYN:
        e, p = _faust_proc(dsp); p.num_voices = voices
        _SYN[name] = (e, p)
    return _SYN[name]

def _render_notes(name, dsp, notes, dur_s, voices=8):
    """notes: list of (midi, vel, start_s, len_s)"""
    e, p = _poly(name, dsp, voices)
    p.clear_midi()
    for m, v, s0, ln in notes: p.add_midi_note(int(round(m)), int(v), float(s0), float(ln))
    e.load_graph([(p, [])])
    e.render(dur_s)
    return e.get_audio()[0].astype(float)

def lead_note(nm, beats, ring=False):
    def mk():
        n = int(beats * BEAT); ln = n / SR * (0.98 if ring else 0.92)
        a = _render_notes('lead', LEAD_DSP, [(midi(nm), 112 if ring else 100, 0.0, ln)], n / SR + 0.12)
        return a[:n] * 1.0
    return memo(('Flead', nm, beats, ring), mk)

def pad_bar(ch):
    def mk():
        n = int(BAR)
        notes = [(midi(nm), 90, 0.0, n / SR * 0.97) for nm in CHORDS[ch][1]]
        return _render_notes('pad', PAD_DSP, notes, n / SR, voices=8)[:n]
    return memo(('Fpad', ch), mk)

def fb_bar(ch):
    def mk():
        n = int(BAR)
        tones = CHORDS[ch][1] + [CHORDS[ch][1][0][:-1] + '5']
        a = _render_notes('fb', FB_DSP, [(midi(nm), 110, 0.0, n / SR * 0.95) for nm in tones], n / SR, voices=8)[:n]
        return a * tremolo_gate(n, S16, 0.6)
    return memo(('Ffb', ch), mk)

# ---------------- sampled Rhodes (jRhodes3d) replaces the homemade FM piano ----------------
_RHODES = {}
for path in glob.glob(_RH + '/*.flac'):
    mm = re.match(r'A_(\d+)__\w+_(\d)-ST', os.path.basename(path))
    if mm: _RHODES.setdefault(int(mm.group(1)), {})[int(mm.group(2))] = path
_RKEYS = np.array(sorted(_RHODES))
_rcache = {}
def _rhodes_sample(key, layer):
    k = (key, layer)
    if k not in _rcache:
        lays = sorted(_RHODES[key]); L = min(lays, key=lambda l: abs(l - layer))
        x, sr = _sf.read(_RHODES[key][L], always_2d=True); x = x.mean(1)
        _rcache[k] = signal.resample_poly(x, SR, sr) if sr != SR else x
    return _rcache[k]
def fm_epiano(f, n, vel=0.8):
    m = 69 + 12 * np.log2(f / 440.0)
    key = int(_RKEYS[np.argmin(np.abs(_RKEYS - m))])
    layers = sorted(_RHODES[key]); layer = layers[min(len(layers) - 1, int(vel * len(layers)))]
    x = _rhodes_sample(key, layer)
    ratio = 2 ** ((m - key) / 12)
    if abs(ratio - 1) > 1e-3:
        x = np.interp(np.arange(0, len(x) - 1, ratio), np.arange(len(x)), x)
    y = np.zeros(n); k = min(n, len(x)); y[:k] = x[:k]
    r = min(int(0.08 * SR), n); y[n - r:] *= np.linspace(1, 0, r)
    return y * 2.2

# ---------------- real drums (Dirt-Samples) ----------------
KICK = np.tanh(1.3 * _mix(_load(f'{_DS}/clubkick/1.wav') * 0.8, _load(f'{_DS}/909/BT0A0A7.WAV') * 0.6))
CLAP = _mix(_load(f'{_DS}/realclaps/2.wav') * 0.8, _load(f'{_DS}/cp/HANDCLP0.wav') * 0.4)
SNARE = _load(f'{_DS}/sd/rytm-01-classic.wav')
HAT_C = _load(f'{_DS}/linnhats/1.wav')
HAT_O = _load(f'{_DS}/808oh/OH25.WAV')
CRASH = _load(f'{_DS}/808cy/' + sorted(os.listdir(f'{_DS}/808cy'))[-1]) * 0.8
REV = CRASH[:int(1.9 * SR)][::-1] * np.linspace(0, 1, min(len(CRASH), int(1.9 * SR))) ** 2
CONGA = {'hi': _load(f'{_DS}/808hc/' + sorted(os.listdir(f'{_DS}/808hc'))[0]),
         'lo': _load(f'{_DS}/808lc/' + sorted(os.listdir(f'{_DS}/808lc'))[0]),
         'slap': _load(f'{_DS}/808mc/' + sorted(os.listdir(f'{_DS}/808mc'))[0])}
RIM = _load(f'{_DS}/808/RS.WAV')
SHK = _load(f'{_DS}/808/MA.WAV') * 0.7
print('rack: rhodes keys', len(_RKEYS), '| drums loaded')
