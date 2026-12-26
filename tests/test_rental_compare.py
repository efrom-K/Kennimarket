import csv
import io
import unittest
from dataclasses import replace

from streamlit.testing.v1 import AppTest
from leadgen.rental_compare import FIELDS, Criteria, read_rentals, compare, rank_rentals, export_reviewed
from leadgen.rental_ui import demo_csv

class RentalTests(unittest.TestCase):
    def setUp(self):
        self.items=read_rentals(demo_csv())
        self.base=self.items[0]
        self.criteria=Criteria()

    def test_group_before_points(self):
        ranked=rank_rentals(self.items,self.criteria)
        self.assertEqual([x.status for x in ranked],["match","match","review","no_match"])
        self.assertEqual(ranked[0].item.id,"S1")
        self.assertEqual(ranked[0].monthly,75500)
        self.assertEqual(ranked[0].initial,147500)

    def test_missing_is_not_zero(self):
        r=compare(replace(self.base,rent=None,commission=None,fees=None),self.criteria)
        self.assertEqual(r.status,"review")
        self.assertIsNone(r.monthly)
        self.assertIsNone(r.initial)
        self.assertIsNone(r.points["commission"])
        self.assertGreater(r.score_max,r.score_min)

    def test_budget_boundary(self):
        self.assertEqual(compare(replace(self.base,rent=75000),self.criteria).status,"match")
        self.assertEqual(compare(replace(self.base,rent=75001),self.criteria).status,"no_match")

    def test_walk_interval(self):
        self.assertEqual(compare(replace(self.base,walk_min=5,walk_max=7),self.criteria).status,"match")
        self.assertEqual(compare(replace(self.base,walk_min=8,walk_max=13),self.criteria).status,"review")
        self.assertEqual(compare(replace(self.base,walk_min=11,walk_max=None),self.criteria).status,"no_match")
        self.assertEqual(compare(replace(self.base,walk_min=None,walk_max=10),self.criteria).status,"match")

    def test_source_and_short_term(self):
        self.assertEqual(compare(replace(self.base,source_kind="category"),self.criteria).status,"review")
        self.assertEqual(compare(replace(self.base,source_kind="category",term="short_term",rent=None),self.criteria).status,"no_match")

    def test_other_hard_criteria(self):
        for item in (replace(self.base,city="Тула"),replace(self.base,rooms=2),replace(self.base,area=34.9)):
            self.assertEqual(compare(item,self.criteria).status,"no_match")

    def test_score_bounds(self):
        full=compare(self.base,self.criteria)
        self.assertAlmostEqual(full.score_min,full.score_max)
        missing=compare(replace(self.base,deposit=None,commission=None,fees=None),self.criteria)
        self.assertLess(missing.score_min,full.score_min)
        self.assertGreaterEqual(missing.score_max,full.score_max)

    def test_export_only_reviewed(self):
        results=rank_rentals([replace(self.base,title="=HYPERLINK(1)"),self.items[2]],self.criteria)
        def output(sel):return list(csv.reader(io.StringIO(export_reviewed(results,sel).decode("utf-8-sig"))))
        self.assertEqual(len(output(set())),1)
        self.assertEqual(len(output({"S1"})),2)
        self.assertTrue(output({"S1"})[1][1].startswith("'="))

    def test_bad_values_and_duplicate_ids(self):
        for rows in ("id,title,evidence,rent\nx,title,text,NaN","id,title,evidence,walk_min,walk_max\nx,title,text,8,2",
                     "id,title,evidence\nx,title,text\nx,title2,text2","id,title,evidence,url\nx,title,text,file:///etc/passwd"):
            with self.subTest(rows=rows),self.assertRaises(ValueError):read_rentals(rows.encode())

    def test_ui_comparison_review(self):
        app=AppTest.from_string("from leadgen.rental_ui import page_rentals\npage_rentals()").run()
        app.button(key="rental_run").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.session_state["rental_results"]),4)
        app.multiselect(key="rental_review").set_value(["S1"]).run()
        self.assertEqual(app.session_state["rental_review"],["S1"])
        app.number_input[1].set_value(60000).run()
        self.assertNotIn("rental_results",app.session_state)
