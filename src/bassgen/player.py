import base64

import streamlit as st

PLAYER_HTML = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="color-scheme" content="light dark">
<style>
  body { margin: 0; display: flex; gap: 8px; align-items: center;
         font-family: system-ui, sans-serif; }
  button { font-size: 16px; padding: 8px 18px; border-radius: 8px; cursor: pointer; }
  #status { font-size: 14px; opacity: 0.7; }
</style>
</head>
<body>
<button id="play" disabled>&#9654; Play</button>
<button id="stop" disabled>&#9632; Stop</button>
<span id="status">Loading...</span>
<script>
const bytes = Uint8Array.from(atob("__WAV__"), (c) => c.charCodeAt(0));
const ctx = new (window.AudioContext || window.webkitAudioContext)();
const playButton = document.getElementById("play");
const stopButton = document.getElementById("stop");
const status = document.getElementById("status");
let buffer = null;
let source = null;

ctx.decodeAudioData(bytes.buffer).then((decoded) => {
  buffer = decoded;
  playButton.disabled = false;
  status.textContent = "Ready";
}).catch((error) => {
  status.textContent = "Could not load the audio: " + error;
});

playButton.onclick = async () => {
  if (source) return;
  await ctx.resume();
  source = ctx.createBufferSource();
  source.buffer = buffer;
  source.loop = true;  // the Web Audio API loops without any gap
  source.connect(ctx.destination);
  source.start();
  playButton.disabled = true;
  stopButton.disabled = false;
  status.textContent = "Playing";
};

stopButton.onclick = () => {
  source.stop();
  source = null;
  playButton.disabled = false;
  stopButton.disabled = true;
  status.textContent = "Stopped";
};
</script>
</body>
</html>
"""


def player_page(wav: bytes) -> str:
    """A small web page with Play/Stop buttons that loops the WAV file."""
    return PLAYER_HTML.replace("__WAV__", base64.b64encode(wav).decode("ascii"))


def loop_player(wav: bytes) -> None:
    """Show Play/Stop buttons that loop the sound without a gap.

    st.audio(loop=True) uses the browser's <audio> element, which has a small
    gap every time it restarts. That breaks the rhythm, so we use the Web Audio
    API, which loops sample-exactly.
    """
    page = player_page(wav)
    if hasattr(st, "iframe"):  # newer Streamlit
        st.iframe(page, height=60)
    else:  # older Streamlit
        from streamlit.components.v1 import html

        html(page, height=60)
