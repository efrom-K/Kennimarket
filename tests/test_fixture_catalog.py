import csv
import io
import unittest
from unittest.mock import patch
import json

from streamlit.testing.v1 import AppTest
from leadgen.fixture_catalog import search,page,get_card,selected_records
from leadgen.studio import rank,reviewed_csv


class CatalogTests(unittest.TestCase):
    def test_pagination_boundaries(self):
        rows=search()
        self.assertEqual(len(rows),10)
        self.assertEqual(len(page(rows,1)[0]),3)
        self.assertEqual(len(page(rows,4)[0]),1)
        for n in (0,5,-1):
            with self.assertRaises(ValueError):page(rows,n)

    def test_fixed_ids_and_categories(self):
        self.assertEqual(len(search("компрессор","Оборудование")),3)
        self.assertEqual(len(search("аптек","Недвижимость")),1)
        self.assertEqual(len(search("nothing here")),0)
        with self.assertRaises(KeyError):get_card("https://example.org")
        with self.assertRaises(KeyError):selected_records(["f01","unknown"])
        with self.assertRaises(ValueError):search(category="other")

    def test_dedup_selection_only(self):
        items,dropped=selected_records(["f01","f10"])
        self.assertEqual((len(items),dropped),(1,1))
        self.assertFalse(items[0].url)
        results=rank(items,"компрессор")
        self.assertEqual(len(list(csv.reader(io.StringIO(reviewed_csv(results,set()).decode("utf-8-sig"))))),1)

    def app(self):
        return AppTest.from_string("from leadgen.fixture_ui import page_fixture\npage_fixture()").run()

    def btn(self,app,key):
        return app.button(key=key)

    def test_ui_open_next_back_filter_analyze_export(self):
        app=self.app()
        self.assertFalse(app.exception)
        self.assertTrue(self.btn(app,"fixture_prev").disabled)
        self.btn(app,"fixture_open_f01").click().run()
        self.btn(app,"fixture_add").click().run()
        self.assertEqual(app.session_state["fixture_picks"],["f01"])
        self.btn(app,"fixture_next").click().run()
        self.assertEqual(app.session_state["fixture_page"],2)
        self.assertIsNone(app.session_state["fixture_detail"])
        self.btn(app,"fixture_next").click().run()
        self.btn(app,"fixture_next").click().run()
        self.assertTrue(self.btn(app,"fixture_next").disabled)
        self.btn(app,"fixture_open_f10").click().run()
        self.btn(app,"fixture_add").click().run()
        self.btn(app,"fixture_prev").click().run()
        app.text_input(key="fixture_query").set_value("аптек").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["fixture_page"],1)
        self.btn(app,"fixture_open_f02").click().run()
        self.btn(app,"fixture_add").click().run()
        self.btn(app,"fixture_run").click().run()
        self.assertFalse(app.exception)
        results,dropped=app.session_state["fixture_results"]
        self.assertEqual((len(results),dropped),(2,1))
        app.multiselect(key="fixture_review").set_value([results[0].item.uid]).run()
        self.assertEqual(app.session_state["fixture_review"],[results[0].item.uid])
        self.btn(app,"fixture_remove_f10").click().run()
        self.assertNotIn("fixture_results",app.session_state)

    def test_ui_semantic_only_selected_card(self):
        app=self.app()
        self.btn(app,"fixture_open_f02").click().run()
        self.btn(app,"fixture_add").click().run()
        app.radio(key="fixture_mode").set_value("Локальная Qwen").run()
        with patch("leadgen.studio.HTTPConnection") as http:
            response=http.return_value.getresponse.return_value
            response.status=200
            answer=dict(criteria_fit="yes",target_side="demand",listing_side="demand",reason="Есть спрос",evidence="Компания ищет под аптеку")
            response.read.return_value=json.dumps({"choices":[{"message":{"content":json.dumps(answer)}}]}).encode()
            self.btn(app,"fixture_run").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(http.return_value.request.call_count,1)
            call=http.return_value.request.call_args.args
            self.assertEqual(call[1],"/v1/chat/completions")
            body=json.loads(call[2])
            self.assertNotIn("tools",body)
            self.assertIn("Компания ищет под аптеку",body["messages"][-1]["content"])
            self.assertNotIn("винтовой компрессор",body["messages"][-1]["content"])
            self.assertEqual(app.session_state["fixture_results"][0][0].verdict,"match")
