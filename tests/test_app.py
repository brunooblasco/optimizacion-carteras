import os
import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")
APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


def test_app_ejecuta_con_datos_de_ejemplo():
    at = st_testing.AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.sidebar.toggle[0].set_value(True)    # datos de ejemplo
    at.sidebar.toggle[2].set_value(True)    # análisis completo
    at.sidebar.button[0].click()
    at.run()
    assert not at.exception
    assert len(at.dataframe) >= 2
