import random

import streamlit as st

from bassgen.audio import MAX_BPM, MIN_BPM, DrumTrack, load_drums, load_samples, render
from bassgen.drums import DRUM_BEATS
from bassgen.generator import MAX_BARS, RHYTHMS, ROOT_FRET, generate
from bassgen.player import loop_player
from bassgen.tab import render_tab

SEED_LIMIT = 1_000_000


def new_seed() -> None:
    st.session_state.seed = random.randrange(SEED_LIMIT)


@st.cache_resource
def get_samples():
    # Cached so the WAV files are read once, not on every rerun
    return load_samples()


@st.cache_resource
def get_drums():
    return load_drums()


st.set_page_config(page_title="Slap Rhythm Trainer", layout="wide", page_icon="🎸")
st.title("Slap Rhythm Trainer")

# The seed lives in session_state so it survives Streamlit rerunning the script
st.session_state.setdefault("seed", random.randrange(SEED_LIMIT))

with st.sidebar:
    st.header("Settings")
    key = st.selectbox("Key", list(ROOT_FRET))
    bars = st.slider("Bars", 1, MAX_BARS, 4)
    level = st.select_slider("Difficulty", options=sorted(RHYTHMS), value=2)
    bpm = st.slider("Tempo (BPM)", MIN_BPM, MAX_BPM, 90)
    metronome = st.checkbox("Metronome", value=True)
    bass_on = st.checkbox("Bass", value=True)
    pad_on = st.checkbox("Synth pad")
    drums_on = st.checkbox("Drums")
    beat = st.selectbox("Beat", list(DRUM_BEATS), disabled=not drums_on)
    st.number_input("Seed", min_value=0, max_value=SEED_LIMIT - 1, step=1, key="seed")
    st.button("New pattern", on_click=new_seed)

seed = int(st.session_state.seed)

try:
    pattern = generate(key, bars, level, seed)
except ValueError as error:
    st.error(f"Could not generate the pattern: {error}")
    st.stop()

st.caption(f"Key {key} · {bars} bars · level {level} · {bpm} BPM · seed {seed}")
st.code(render_tab(pattern), language=None)


try:
    samples = get_samples()
    track = DrumTrack(get_drums(), beat) if drums_on else None
    pad_root = 28 + ROOT_FRET[key] if pad_on else None
    wav = render(pattern, bpm, samples, metronome, track, bass_on, pad_root)
    loop_player(wav)
except (FileNotFoundError, ValueError) as error:
    st.warning(f"Audio unavailable: {error}")
