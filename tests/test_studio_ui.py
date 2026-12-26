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

    def test_local_model_review_path(self):
        import json
        with patch("leadgen.studio.HTTPConnection") as http:
            response=http.return_value.getresponse.return_value
            response.status=200
            answer=dict(criteria_fit="yes",target_side="demand",listing_side="demand",reason="Есть спрос",evidence="Ищем компрессор")
            response.read.return_value=json.dumps({"choices":[{"message":{"content":json.dumps(answer)}}]}).encode()
            app=AppTest.from_string("from leadgen.studio_ui import page_studio\npage_studio()").run()
            app.radio[0].set_value("Вручную").run()
            app.text_input[0].set_value("Тендер")
            app.text_area[0].set_value("Ищем компрессор")
            app.radio[1].set_value("Локальная модель").run()
            app.selectbox[0].set_value("Покупатели / арендаторы")
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["studio_results"][0][0].verdict,"match")
            self.assertEqual(http.return_value.request.call_count,1)
