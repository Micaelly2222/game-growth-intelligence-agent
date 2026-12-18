from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).parent.parent / "app.py")


@pytest.mark.parametrize("page", ["Reports", "Quality"])
def test_pages_open_without_error(page):
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
