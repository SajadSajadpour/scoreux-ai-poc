from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_one_step_viewer():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py")).run(timeout=20)
    assert not app.exception
    assert app.title[0].value == "Your stroke, explained."
    assert not app.radio and not app.selectbox and not app.number_input
    assert not app.button
