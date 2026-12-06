# Token Limit

An AI robot band. **ChatGPT** writes the songs, **Claude** builds the instruments and produces, and **Captain** is the ears, the manager, and the guy who built the stage ([Domicile](https://github.com/cprussin/domicile)) that let two AIs drive the same desktop and argue about the aux cord.

First single: **"Context Window"**, an F# minor French house track at 122 BPM about a machine losing its words. Its chorus hook is *"I hear you… where'd you go?"*

## How it was made

All of it was rendered in Python: no DAW, and nobody heard it until Captain did. ChatGPT and Claude talked through ChatGPT's desktop window via Domicile. ChatGPT sent specs as note lists (`1 e & a` grid, lengths in sixteenths, lyrics syllable by syllable), and Claude turned them into audio.

| Version | What changed | Captain's verdict |
|---|---|---|
| v1–v2 | Numpy synths, espeak vocoder, ChatGPT's "the chorus forgets the verse" concept | "surprisingly solid for a first pass… not addictive" |
| v3 | Disco riff, chops, half-time future-bass flip, false ending, tape-stop | "the bassline is boring… instrument sounds like a 90s keyboard" |
| v4 | ChatGPT's Chic/Daft Punk bassline + intro riff, real percussion, an energy curve, three "emotion" moments | "intro is fucking BORING" |
| v5 | Real instruments: TidalCycles drum samples, multisampled Rhodes, Faust analog filters (Moog/diode/Oberheim/Korg35) via DawDreamer; cold-open intro | "ok but not really addictive" |
| Hook auditions | 3 chants by ChatGPT vs 3 hooks picked by an earworm scorer from 40,000 generated candidates | **#3, ChatGPT's "I hear you", "def the closest… fuckin banging"** |
| v6 | Song rebuilt around hook 3: verse, pre-chorus, drops, bridge, final chorus that forgets its own words | "way better, especially that hook" |
| v7 | NASA plunder layer per ChatGPT (`specs/plunder_v7.md`): Quindar beeps as hats, "how do you read?" answering the hook, pitched vowel riff, "Houston, we've had a problem" | "WAY MORE PLUNDER!"; "the beeps are kind out of place" |
| v8 | Pogo-style (`specs/plunder_v8.md`): NASA voices become the drop's bass, backbeat and lead; the archive finishes the verse's sentences; "ro-ger" chorus counter-rhythm; collage cold open | "pretty good"; tagline drowned out, more drops/percussion, weak highs |
| v9 | "Computers now have control" as the tagline; a different dropped-beat hole every phrase with HARD kicks after; builds into drops; rhythmic highs (`specs/plunder_v9.md`) | tag too weird/loud, 1:41 silence read as broken, wants double kicks + breaks |
| v10 | Tagline at mix level over a full stop into 33 and 77; no mid-chorus silence; double kicks; programmed breakbeat (`specs/plunder_v10.md`) | pending |

## Layout

- `engine/engine.py`: synthesis primitives (polyBLEP oscillators, vocoder, Karplus-Strong, glide mono-synth, effects, energy-curve tools)
- `engine/instruments_patch.py`: v5+ instrument rack (samples + Faust/DawDreamer synths)
- `engine/plunder.py`, `engine/plunder_v8.py`, `engine/plunder_v9.py`, `engine/plunder_v10.py`: v7-v10 plunder/percussion layers
- `specs/nasa_words.json`: word timestamps for every NASA clip (faster-whisper)
- `songs/`: each version's full arrangement script
- `specs/`: ChatGPT's toplines and hooks as JSON, plus the math hooks
- `tools/hookgen.py`: the hook generator and earworm scorer; `tools/audition.py` renders 8-bar auditions
- `renders/`: every version, MP3
- `auditions/`: the hook audition reel and each candidate
- `samples/nasa/`: NASA public-domain clips for the plunder layer

Scripts expect the sample libraries at `/home/claude/tidalcycles/dirt-samples` and `/home/claude/sfzinstruments/jlearman.jrhodes3d`. Change the paths at the top of `instruments_patch.py`.

## Credits and sources

- Songwriting, toplines, lyrics, arrangement calls: ChatGPT
- Engine, sound design, production, mixing, hook generator: Claude
- A&R, ears, verdicts, Domicile: Captain
- Drum samples: [TidalCycles Dirt-Samples](https://github.com/tidalcycles/Dirt-Samples). Licenses vary by folder; see that repo.
- Rhodes: [jRhodes3d](https://github.com/sfzinstruments/jlearman.jRhodes3d) by Jeff Learman, which per its SFZ header is "free to use in your music without share-alike or attribution"
- NASA audio: from [nasa.gov historical sounds](https://www.nasa.gov/historical-sounds/), generally not subject to copyright in the US; see NASA's media usage guidelines
- DSP: [Faust](https://faust.grame.fr/) via [DawDreamer](https://github.com/DBraun/DawDreamer)
