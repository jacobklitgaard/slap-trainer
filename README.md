# Slap Rhythm Trainer

A Streamlit app that generates slap-bass patterns, shows them as tablature and plays
them back in the browser: your own recorded bass samples, a metronome, an optional drum
beat and an optional synth pad, in a gapless loop. No accounts, no internet needed once
it runs.

## Why

Learning slap bass is mostly about rhythm: when to use thumb, pop and ghost notes.
Finding new material to practise on is the slow part. Sheet music does not exist for
most of it, backing tracks always play the same thing, and a chord chart does not
tell you *how* to slap it.

This app gives a bassist a fresh, playable pattern in one click, at any tempo, in any
key, and lets you hear exactly how it should sound, looping until you stop it.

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

## Using the app

1. Pick a key, the number of bars (1-8) and a difficulty level (1-3) in the sidebar.
2. Press **New pattern** for a fresh pattern. The tab and the player update.
3. Press play. The pattern loops until you stop it.
4. Change the tempo (40-240 BPM), turn the metronome, drums (Rock or Funk) and the synth
   pad on or off, or mute the bass to play along yourself.

### Reading the tab

One bar looks like this:

```
   Bar 1
   1  e  &  a   2  e  &  a   3  e  &  a   4  e  &  a
   T  .  x  T   T  T  x  T   P  x  P  x   P  .  .  x
G |------------ ------------ 0-----4----- ------------|
D |------------ ------------ ------------ 2--------x--|
A |---------2-- 2--2--x----- ------------ ------------|
E |3-----x----- ---------0-- ---x-----x-- ------------|
```

The top row counts the 16th notes. The second row is the stroke: `T` = thumb,
`P` = pop, `x` = ghost note (muted), `.` = rest. The numbers are frets.

## What it does

- Generates 1-8 bars of slap patterns in 8 keys (E to B) and 3 difficulty levels
- Uses every 16th note of the bar, with thumb double strokes, pop runs and ghost notes
- Thumb notes are on the E and A strings, pops on the D and G strings
- Level 1 is root and octave. Level 2 adds third, fifth and seventh. Level 3 adds more
  octaves and more ghost notes
- Often plays a note's octave right after it, as a pop after a thumb
- Sometimes plays the root on the A string instead of the E string
- Plays with your own recorded samples, pitch shifted for the few notes in between
- Optional metronome, drum beat (Rock, Funk) and synth pad on the root
- Tempo from 40 to 240 BPM and a mute button for the bass
- Loops without a gap

## How the patterns are made

The generator is rule-based, not AI. For a given seed it draws two bars (a question and
an answer) by chance, 16th note by 16th note, with different chances per level. The
draw has to follow rules, for example:

- the first sound of a bar is a note, never a ghost note
- never two ghost notes in a row
- two pops in a row must be different tones
- a ghost note next to a pop is a thumb ghost note
- the second bar of a phrase ends on another tone, leading back to the root

If a draw breaks a rule, it is drawn again. Later bars repeat the phrase and change it a
little. Each press of **New pattern** draws a new random seed. Because the generator is
seeded, the same seed always gives the same pattern, which makes it reproducible and
testable (see `tests/test_generator.py`).

## Project structure

```
src/bassgen/
  model.py       data types: Hit, Pattern, Stroke, and the fretboard maths
  generator.py   the rule-based pattern generator
  tab.py         turns a pattern into tablature text
  audio.py       loads samples, pitch shifts and mixes a pattern into a WAV
  drums.py       the drum beats
  pad.py         the synth pad
  player.py      a small Web Audio player that loops the sound in the browser
  app.py         the Streamlit app
tests/           pytest tests for every module
```

## Develop

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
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
as readable tab and plays it with real bass sounds, all in one place.

## Known limitations

- The rules make the patterns playable, but not always musical. Some patterns sound
  better than others, and there are no chord changes
- Most notes are real recordings (one octave plus a note, E to E2, for both thumb and pop).
  The few higher notes are pitch shifted by up to 5 semitones, which stretches the sound
  and makes it less natural
- Standard EADG tuning only, and no chord progressions
- The drum beats are simple: two patterns, no fills
- The audio player needs a browser that supports the Web Audio API
- Not covered: sheet-music notation, MIDI export, more styles

## Credits

- **Drum samples** (kick, snare, hi-hat): from Cyclick Samples.
- **Bass samples** (thumb, pop, ghost notes): recorded by the author.
- **Synth pad and metronome click**: generated in code (`pad.py`, `audio.py`).