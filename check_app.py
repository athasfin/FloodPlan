"""Smoke-test every local workspace with its default example in the image."""
from streamlit.testing.v1 import AppTest

app = AppTest.from_file("app.py", default_timeout=60).run()
assert not app.exception and len(app.radio[0].options)==6, app.exception
for name in app.radio[0].options:
    app.radio[0].set_value(name).run()
    if app.exception or app.error:
        raise RuntimeError((name,app.exception,app.error))
    print("Passed",name)
