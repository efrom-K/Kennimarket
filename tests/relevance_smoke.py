"""Frozen offline test corpus. Public-source rows are original short paraphrases
of titles/snippets from a manual web search of official docs, not downloaded pages.
All commercial rows are fictional. No source URL is ever requested by the program.
"""
import sys
import time
import statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from leadgen.studio import Listing, rank

# task, source, title, supplied summary, expected
CASES = (
 ("Find Rust tutorials explaining ownership and borrowing", "https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html", "References and Borrowing", "The Rust book covers references that let a variable access another value without taking its ownership.", "match"),
 ("Find Rust tutorials explaining ownership and borrowing", "https://docs.kernel.org/admin-guide/cgroup-v2.html", "Control Group v2", "The kernel documentation explains cgroup resource controllers and their hierarchy.", "no_match"),
 ("Find Python CSV import and export documentation","https://docs.python.org/3/library/csv.html","csv — CSV file reading and writing","Python csv supports reading and writing rows in comma-separated text files.", "match"),
 ("Find Python CSV import and export documentation","https://docs.python.org/3/library/sqlite3.html","sqlite3 — database interface","Python's sqlite3 module provides an SQL interface for SQLite databases.", "no_match"),
 ("Find Linux cgroup memory accounting documentation","https://docs.kernel.org/admin-guide/cgroup-v2.html","Control Group v2","Linux documentation describes memory controller accounting and resource management.", "match"),
 ("Find Linux cgroup memory accounting documentation","https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html","What is Ownership?","Rust's ownership model uses compiler-checked rules to manage memory.", "no_match"),
 ("Кто закупает услуги юридического сопровождения?", "", "Консультации для предприятия","Завод ищет юридическую фирму на абонентское сопровождение договоров.","match"),
 ("Кто закупает услуги юридического сопровождения?", "", "Юридические услуги","Наша фирма предлагает юридическое сопровождение предприятий.","no_match"),
 ("Найдите арендаторов торговых помещений", "", "Новый филиал","Розничная сеть подбирает помещение 90 м² для аренды под магазин.","match"),
 ("Найдите арендаторов торговых помещений", "", "Свободный павильон","Предлагаем торговое помещение 100 м² в аренду.","no_match"),
 ("Find buyers of used forklifts", "", "Procurement request","Warehouse team needs to purchase a used forklift, 2 tonnes capacity.","match"),
 ("Find buyers of used forklifts", "", "Warehouse equipment","Supplier sells used forklifts and offers short-term rental.","no_match"),
 ("Найти собственников, сдающих офисы", "", "Офис в центре","Мы собственники, предлагаем офис 120 м² в аренду.","match"),
 ("Найти собственников, сдающих офисы", "", "Офис в центре","Я агент и представляю собственника офисного помещения.","no_match"),
 ("Найти покупателей промышленных генераторов","", "Генератор","Организация ищет генератор для закупки, мощность от 30 кВт.","match"),
 ("Найти покупателей промышленных генераторов","", "Генератор","Организация обсуждает обслуживание имеющегося генератора; план закупки не указан.","uncertain"),
 ("Find buyers of commercial refrigeration equipment in Leeds", "", "New store","Our Leeds store wants to purchase a commercial freezer.","match"),
 ("Find buyers of commercial refrigeration equipment in Leeds", "", "New store","Our Bristol store wants to purchase a commercial freezer, Bristol delivery only.","no_match"),
)

def evaluate(model,endpoint,rank_fn=rank):
    total={}
    for i,(query,url,title,body,expected) in enumerate(CASES):
        row=Listing(title,body,url,"official paraphrase" if url else "synthetic",str(i))
        start=time.monotonic()
        result=rank_fn([row],query,model,endpoint)[0]
        elapsed=time.monotonic()-start
        group="public docs" if url else "synthetic"
        group_results=total.setdefault(group,[])
        group_results.append((expected,result.verdict,bool(result.evidence),elapsed))
        print(f"{i+1:02} {group:11} {expected:9} {result.verdict:9} {elapsed:.2f}s evidence={bool(result.evidence)}",flush=True)
    for group,rows in total.items():
        n=len(rows)
        print(group, "exact",sum(e==r for e,r,q,t in rows),"/",n,
              "false_matches",sum(r=="match" and e!="match" for e,r,q,t in rows),
              "evidence",sum(q for e,r,q,t in rows),"/",n,
              "p50",round(statistics.median(t for e,r,q,t in rows),2),flush=True)

if __name__=="__main__":
    evaluate(*sys.argv[1:3])
