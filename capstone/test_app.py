import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class CapstoneAppTests(unittest.TestCase):
    def test_offline_default_and_manual_review(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=45).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "Defer")
        self.assertTrue(any("Unmapped fund NAV 85.00%" in row.value for row in app.markdown))
        app.radio[0].set_value("Manual review").run()
        app.selectbox[0].set_value("downside")
        app.multiselect[0].set_value(["E1"])
        app.text_area[0].set_value("Lower realized prices could compress gross margins and slow revenue growth.")
        app.run()
        app.checkbox[0].set_value(True)
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "Defer")
        self.assertTrue(any("Accepted scenario" in item.value for item in app.success))
        self.assertTrue(any("Unmapped fund NAV 85.00%" in row.value and "awaiting scenario review" not in row.value
                            for row in app.markdown))
