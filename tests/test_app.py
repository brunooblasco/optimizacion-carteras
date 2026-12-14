import os
import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")
APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


def test_app_ejecuta_con_datos_de_ejemplo():
    at = st_testing.AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception
    at.sidebar.checkbox[0].check()          # datos de ejemplo
    at.sidebar.button[0].click()
    at.run()
    assert not at.exception
    assert len(at.metric) == 3
    assert len(at.dataframe) >= 3
