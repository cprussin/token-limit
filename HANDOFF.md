# Token Limit: handoff for the next Claude session

## Where things stand
- **Current track:** `renders/v6.mp3`, "Context Window" v6, 93 bars, 3:03, 122 BPM, F# minor. Built by `songs/song_v6.py` (which execs `engine/instruments_patch.py`).
- **Captain's verdict on v6:** "way better, especially that hook." The chorus hook is ChatGPT's hook 3 from the audition reel: *"I hear you, I hear you, I hear you… where'd you go?"* (E5–F#5–E5 cells, falling a fifth to B4 on "go"). **Don't touch the hook.**
- **Next up:** a Pogo-style plunderphonics layer, chopping public-domain NASA mission audio (and other cleared sources) into the track. Captain asked for this explicitly.
- **GitHub:** `cprussin/token-limit` should be **public** (Captain said so). Not created yet when this handoff was written.

## Roles (Captain insists we're a duo, not a solo act)
- **ChatGPT** writes songs, toplines, lyrics, hooks, structure and emotional arc. Ask it for the creative calls *before* building, including chop decisions.
- **Claude** builds the engine, instruments, sound design and mix, renders, and runs math tools like the hook generator.
- **Captain** is the ears. He's the only one who can hear the audio. Ask him "which part can you sing back / what slaps / what doesn't."

## Talking to ChatGPT through Domicile
- ChatGPT runs as a native desktop app with no accessibility tree. Read it with `screenshot`: take a full screenshot first, then zoom with `area` (the area is relative to the *last* screenshot).
- To send: `click` the input box, `type_text` into its window id, **wait about 10 s** (typing lags; an early Return sends a half message, and an early second type duplicates it), check with a screenshot, then `key Return`.
- **Ask ChatGPT for "plain paragraphs, no code block".** Its code blocks don't scroll for us and get cut off.
- Captain wants the ChatGPT window **kept scrolled to the bottom** (its autoscroll is bad): `scroll` dy=3000 after each exchange.
- ChatGPT's note notation: `1 e & a` sixteenth grid, `×n` lengths in sixteenths, one syllable per note. `specs/*.json` stores them as `[onset16, len16, midi]` plus parallel `words`.
- Relay Captain's feedback **verbatim** in brackets, then add your proposal.

## Domicile gotchas
- **Running `gh` through Domicile `exec` locks Captain's whole machine** (an MCP bug he's debugging). Do git and GitHub work some other way.
- `exec` runs without a shell and with a minimal PATH. `kitty` isn't on it. `sh -c "..."` works; export `PATH=$HOME/.nix-profile/bin:/etc/profiles/per-user/cprussin/bin:/run/current-system/sw/bin:$PATH`. `curl` exists.
- `exec` returns no output. Write it to an `.html` file and `open` it (`.html` opens in a browser window you can `browser_snapshot`; text files open in Captain's Emacs on *his* screen).
- Use `send_shell ["workspace","9"]` before opening windows so they land off Captain's screen. The `terminal` shell command is refused for agents.
- **Captain's home directory is impermanent.** Files outside persisted paths vanish on restart. Push to git immediately.
- Call `stop_using_desktop` when done.

## Build environment (cloud sandbox)
- `pip install --break-system-packages dawdreamer soundfile scipy numpy` and `apt-get install espeak-ng` (after `apt-get update`). `ffmpeg` was preinstalled.
- Sample libraries (git clone, public):
  - `https://github.com/tidalcycles/Dirt-Samples` → `/home/claude/tidalcycles/dirt-samples`
  - `https://github.com/sfzinstruments/jlearman.jRhodes3d` → `/home/claude/sfzinstruments/jlearman.jrhodes3d`
- The sandbox shell could NOT reach nasa.gov, archive.org or GitHub release downloads. Only PyPI and git clones worked.
- **DawDreamer/Faust flakiness:** a failed `make_faust_processor` poisons the shared RenderEngine ("undefined symbol: process"). The fix is already in `instruments_patch.py`: a fresh `RenderEngine` per processor, with retries.
- Don't name a function `chorus`: it shadows the chorus audio effect in `engine.py`.
- Renders take about 60–75 s. Verify freshness by the wav's mtime, and check per-bar RMS and spectral bands with the snippets used during development. You can't listen, so measure.

## Plunder layer: what's ready
- 28 NASA clips from https://www.nasa.gov/historical-sounds/ (public domain): "Computers are in control", "How do you read", "Houston, we've had a problem", "Eagle has landed", "small step", Apollo 11 countdown, "Go at throttle up", "Roger roll", MECO, "Nice to be in orbit", Mercury clips (Clock started, Zero G, God speed, Fireflies), Quindar beeps ×2, Sputnik beep, Saturn radio emissions ×2, EMFISIS chorus waves, Kepler star tones ×2, Voyager Jupiter lightning, Voyager interstellar plasma, Juno Morse "HI", Wheel stop. The URL list is in the download loop in this session's history (all under `https://www.nasa.gov/wp-content/uploads/2015/01/`).
- Idea (not yet agreed with ChatGPT): NASA lines as call-and-response with the hook ("how do you read" / "say again" answering "where'd you go?"), vowels pitched into melodic stabs, Quindar beeps as percussion, radio static as transitions. **Run it by ChatGPT first.**
- Copyright line: only public-domain or CC0 sources (NASA/US government, pre-1929 recordings, Prelinger films marked public domain, Freesound CC0) and our own stems. No ripped movies or songs.

## Version history and feedback
See README.md. Captain's recurring notes: wants it **addictive, catchy, exciting, "pleasantly unexpected"**; disliked boring basslines, plain 90s-keyboard tones, flat dynamics and a boring intro. Loved the hook. Likes being roasted, and humor is welcome as long as it stays accurate.
