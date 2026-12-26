import csv
import io
import json
import unittest
from unittest.mock import patch, MagicMock

from leadgen.studio import parse_records, decide, rank, reviewed_csv, _local_completion

def records(*rows):
    return parse_records(("\n".join(json.dumps(x) for x in rows)).encode(),"test.jsonl")

A={"title":"Test","text":"I buy printing presses.","url":"https://example.org/a","source":"test"}
B={"title":"Offer","text":"I sell printing presses."}

class StudioTests(unittest.TestCase):
    def test_import_dedupe(self):
        items,n=records(A,dict(A,url="https://example.org/b"),dict(A,title="Different"),B)
        self.assertEqual((len(items),n),(2,2))
    def test_invalid_missing_fields(self):
        with self.assertRaises(ValueError): records(dict(text="ok"))
    def test_reject_url(self):
        for url in ["file:///etc/hosts","https://user:pass@example.org","javascript:alert(1)"]:
            with self.subTest(url=url), self.assertRaises(ValueError): records(dict(A,url=url))
    def test_invalid_field(self):
        with self.assertRaises(ValueError): records(dict(A,text=["bad"]))
    def test_limits(self):
        with self.assertRaises(ValueError): records(*([A]*101))
        with self.assertRaises(ValueError): records(dict(A,text="x"*4001))
        with self.assertRaises(ValueError): parse_records(b"x"*2000001,"a.csv")
    def test_csv_bom(self):
        rows,n=parse_records("title,text\nrow,hello\n".encode("utf-8-sig"),"test.csv")
        self.assertEqual(rows[0].text,"hello")
    def test_lexical(self):
        rows,_=records(A,B)
        self.assertEqual([x.verdict for x in rank(rows,"buy")],["candidate","uncertain"])
    def test_grounded(self):
        rows,_=records(A,B)
        def mock(task,item,model,base):
            return {"criteria_fit":"yes",
                    "reason":"Self-described intent.","evidence":item.text,
                    "target_side":"demand","listing_side":"demand" if item.title=="Test" else "supply"}
        result=rank(rows[::-1],"Buyers","test",completion=mock)
        self.assertEqual([r.verdict for r in result],["match","no_match"])
    def test_fabricated_quote(self):
        item=records(A)[0][0]
        self.assertEqual(decide(item,{"criteria_fit":"yes","reason":"seller","evidence":"I am the owner"}).verdict,"uncertain")
        self.assertEqual(decide(item,{"criteria_fit":"yes","reason":"seller","evidence":""}).verdict,"uncertain")
        self.assertEqual(decide(item,None).verdict,"uncertain")
    def test_endpoint(self):
        item=records(A)[0][0]
        for base in ["https://external.example/v1","http://127.0.0.1@external.example/v1","http://localhost/v1?redirect=1"]:
            with self.subTest(base=base), self.assertRaises(ValueError):
                _local_completion("owners",item,"qwen",base)
    @patch("leadgen.studio.HTTPConnection")
    def test_redirect_never_followed(self, http):
        http.return_value.getresponse.return_value.status=302
        with self.assertRaisesRegex(ValueError,"302"):
            rank(records(A)[0],"buyers","qwen")
        self.assertEqual(http.return_value.request.call_count,1)
    @patch("leadgen.studio.HTTPConnection")
    def test_tool_call_ignored(self,http):
        resp=http.return_value.getresponse.return_value
        resp.status=200
        resp.read.return_value=b'{"choices":[{"message":{"tool_calls":[{}]}}]}'
        self.assertEqual(rank(records(A)[0],"buyers","qwen")[0].verdict,"uncertain")
    def test_export_is_opt_in(self):
        rows,_=records(dict(A,title="=HYPERLINK(1)"),B)
        results=rank(rows,"buyers")
        def table(ids):
            return list(csv.reader(io.StringIO(reviewed_csv(results,ids).decode("utf-8-sig"))))
        self.assertEqual(len(table(set())),1)
        result=table({rows[0].uid})
        self.assertEqual(len(result),2)
        self.assertTrue(result[1][0].startswith("'="))
    def test_opposite_actor_never_matches(self):
        item=records(B)[0][0]
        answer={"target_side":"demand","listing_side":"supply","criteria_fit":"yes","reason":"related","evidence":item.text}
        self.assertEqual(decide(item,answer).verdict,"no_match")
        self.assertEqual(decide(item,dict(answer,listing_side="unknown")).verdict,"uncertain")
        self.assertEqual(decide(item,dict(answer,target_side="supply"),side="demand").verdict,"no_match")
    def test_owner_requires_explicit_evidence(self):
        def mock(task,item,model,base):
            return dict(criteria_fit="yes",target_side="supply",listing_side="supply",reason="Предложение",evidence=item.text)
        for text,expected in [("Я брокер, представляю собственника","no_match"),("Сдаю офис","uncertain"),
                              ("Я собственник, сдаю офис","match")]:
            result=rank(records(dict(title="Офис",text=text))[0],"Найти собственников","qwen",completion=mock)
            self.assertEqual(result[0].verdict,expected)
    def test_role_in_query_is_sought_actor_not_counterparty(self):
        def answer(task,item,model,base):
            return dict(criteria_fit="yes",target_side="supply",listing_side="demand",
                        reason="Арендатор ищет площадь",evidence=item.text)
        item=records(dict(title="Склад",text="Снимем склад 600 м² под товары"))[0]
        self.assertEqual(rank(item,"Найди арендаторов для собственника склада","q",completion=answer)[0].verdict,"match")
    def test_plural_broker_never_owner(self):
        def answer(task,item,model,base):
            return dict(criteria_fit="yes",target_side="supply",listing_side="supply",reason="Предложение",evidence=item.text)
        item=records(dict(title="Склад",text="Мы брокеры, работаем напрямую от собственника"))[0]
        self.assertEqual(rank(item,"Найти собственников","q",completion=answer)[0].verdict,"no_match")
        item=records(dict(title="Склад",text="Сдача напрямую от собственника"))[0]
        self.assertEqual(rank(item,"Найти собственников","q",completion=answer)[0].verdict,"uncertain")
    def test_information_mode_has_no_transaction_side_requirement(self):
        def answer(task,item,model,base):
            return dict(criteria_fit="yes",target_side="unknown",listing_side="unknown",reason="Документация",evidence=item.text)
        item=records(dict(title="Rust",text="Ownership and borrowing documentation"))[0]
        self.assertEqual(rank(item,"Find Rust docs","q",completion=answer,side="either")[0].verdict,"match")
    def test_bad_criteria(self):
        with self.assertRaises(ValueError): rank([],"   ")

if __name__=="__main__":
    unittest.main()
