import base64

from bassgen.player import player_page


def test_player_page_contains_the_sound_and_loops():
    wav = b"RIFF fake wav data"
    page = player_page(wav)
    assert base64.b64encode(wav).decode("ascii") in page
    assert "source.loop = true" in page
    assert "__WAV__" not in page
