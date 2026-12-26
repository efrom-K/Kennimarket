"""Optional local integration benchmark: python tests/model_smoke.py MODEL URL.

Artificial cases only. This small, non-independent suite is not an accuracy estimate.
"""
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from leadgen.studio import Listing, rank

def run(model, endpoint):
    cases=[
        ("Find compressor buyers","Our workshop wants to purchase a 15 kW compressor.","match"),
        ("Find compressor buyers","We sell new and used compressors of various sizes.","no_match"),
        ("Find prospective tenants","Our pharmacy wants to rent a retail space.","match"),
        ("Find prospective tenants","The owner offers a retail space for rent.","no_match"),
        ("Нужны покупатели промышленных принтеров","Купим промышленный принтер для этикеток, нужен безнал.","match"),
        ("Нужны покупатели промышленных принтеров","Производим и продаём принтеры для этикеток.","no_match"),
        ("Найти собственников, сдающих склад","Я собственник, сдаю склад площадью 600 м².","match"),
        ("Найти собственников, сдающих склад","Я брокер, представляю собственника склада. Помогу снять помещение.","no_match"),
        ("Ищем арендаторов торговых помещений","Для нового филиала хотим арендовать 120 м² под магазин.","match"),
        ("Ищем арендаторов торговых помещений","Сдаём своё торговое помещение в центре.","no_match"),
    ]
    n=0
    for i,(query,body,expected) in enumerate(cases,1):
        item=Listing("Record "+str(i),body,"","synthetic",str(i));start=time.monotonic()
        result=rank([item],query,model,endpoint)[0]
        n+=int(result.verdict==expected)
        print(f"{i:02} {expected:8} {result.verdict:9} {time.monotonic()-start:.2f}s", flush=True)
    print(f"{n}/{len(cases)} expected verdicts on synthetic fixtures only.",flush=True)
    return n,len(cases)

if __name__=="__main__":
    run(*sys.argv[1:3])
