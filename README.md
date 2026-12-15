# Slap Rhythm Trainer

A Streamlit app that generates slap-bass rhythm patterns, shows them as tablature
and plays them back with real bass samples, a metronome and an optional drum beat.
Everything runs in one app: no external programs, no accounts, no internet needed.

## Why

Learning slap bass is mostly about rhythm: when to use thumb, pop and ghost notes.
Finding new material to practise on is the slow part. Sheet music does not exist for
most of it, backing tracks always play the same thing, and a chord chart does not
tell you *how* to slap it.

This app gives a bassist a fresh, playable pattern in one click, at any tempo, in any
key, and lets you hear exactly how it should sound.

## What it does

- Generates 1-8 bars of slap patterns in any of 8 keys and 3 difficulty levels
- Shows them as 16th-note tablature with a row for the stroke (thumb, pop, ghost)
- Plays them with recorded bass samples, with a tempo from 40 to 240 BPM
- Optional metronome and drum beat (Rock, Funk)
- The same seed always gives the same pattern, so you can share a pattern by sharing a number

### Reading the tab

```
   1e&a2e&a3e&a4e&a
   T-xTP-x-T-xP-xT-
G |----------------|
D |----2------2----|
A |--x---x---x--x--|
E |0--0----0-----3-|
```

The top row is the 16th-note count. The second row is the stroke:
`T` = thumb, `P` = pop, `x` = ghost note (muted), `-` = rest.

## How the patterns are made

The generator is rule-based, not AI. Each difficulty level has a few hand-written
rhythm templates. For a given seed it picks one, keeps the first bar as written and
varies the next bar a little (adding or removing ghost notes). Every bar starts with
a thumb on the root note, and pops are played an octave above it. Because it uses a
seeded random generator, the result is reproducible and testable.

## Run it

### With Docker (recommended)

You need [Docker](https://docs.docker.com/get-docker/) with Compose.

```bash
git clone https://github.com/jacobklitgaard/slap-trainer
cd slap-trainer
docker compose up --build
```

Open http://localhost:8501.

### With uv, without Docker

You need [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/jacobklitgaard/slap-trainer
cd slap-trainer
uv run streamlit run src/bassgen/app.py
```
```

## How it compares to existing tools

| Tool | What it does | What it does not do |
| --- | --- | --- |
| iReal Pro | Play-along chord charts with an automatic band | Does not show or teach specific bass rhythms |
| Band-in-a-Box | Generates full accompaniment from chords | Not focused on slap technique; complex and paid |
| Guitar Pro | Tab editor and player | You must write the tabs yourself |
| YouTube backing tracks | Endless music to play along with | Fixed content, no tab, no tempo or key control |
| Asking an AI chat for a bass line | Quick text suggestions | Cannot play it back, and the tab is often wrong |

This app does one narrow thing: it generates a new slap rhythm on demand, shows it
as readable tab and plays it, all in one place.

## Limitations

- Patterns come from a small set of templates, so variety is limited
- Pitch shifting stretches the samples, so notes far from the recorded pitch sound less natural
- Standard EADG tuning only, no chord progressions
- Not yet covered: sheet-music notation, MIDI export, more styles

## Credits

- **Drum samples** (kick, snare, hi-hat): from Cyclick Samples.
- **Bass samples** (thumb, pop, ghost notes): recorded by the author.
- **Synth pad and metronome click**: generated in code (`pad.py`, `audio.py`).