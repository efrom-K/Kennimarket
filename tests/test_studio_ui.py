import os
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

class StudioUITests(unittest.TestCase):
    def test_demo_review_reset(self):
        app=AppTest.from_string("from leadgen.studio_ui import page_studio\npage_studio()").run()
        self.assertFalse(app.exception)
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.expander),4)
        self.assertEqual(len(app.session_state["studio_results"][0]),4)
        uid=app.session_state["studio_results"][0][0].item.uid
        app.multiselect[0].set_value([uid]).run()
        self.assertEqual(app.session_state["studio_review"],[uid])
        app.text_input[0].set_value("Арендатор аптеки").run()
        self.assertFalse(app.exception)
        self.assertNotIn("studio_results",app.session_state)
    def test_manual_form(self):
        app=AppTest.from_string("from leadgen.studio_ui import page_studio\npage_studio()").run()
        app.radio[0].set_value("Вручную").run()
        app.text_input[0].set_value("Ищу помещение")
        app.text_area[0].set_value("В Москве ищем помещение для кафе.")
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.expander),1)
