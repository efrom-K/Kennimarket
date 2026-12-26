"""Deterministic comparison of operator-supplied rental records. No fetching or crawling."""
import csv
from dataclasses import dataclass
import io
import math
from urllib.parse import urlsplit

FIELDS = ("id","title","city","rooms","rent","area","walk_min","walk_max","term","deposit",
          "commission","fees","source_kind","url","evidence")
WEIGHTS = {"commission":30,"monthly":25,"initial":15,"area":15,"walk":15}

@dataclass(frozen=True)
class Criteria:
    city: str = "Москва"
    rooms: int = 1
    max_rent: float = 75000
    min_area: float = 35
    max_walk: float = 10

@dataclass(frozen=True)
class Rental:
    id: str
    title: str
    city: str
    rooms: object
    rent: object
    area: object
    walk_min: object
    walk_max: object
    term: str
    deposit: object
    commission: object
    fees: object
    source_kind: str
    url: str
    evidence: str

@dataclass(frozen=True)
class Comparison:
    item: Rental
    status: str
    hard: tuple
    points: dict
    score_min: float
    score_max: float
    monthly: object
    initial: object


def _number(row,key):
    val=(row.get(key) or "").strip()
    if not val:
        return None
    n=float(val)
    if not math.isfinite(n) or not 0<=n<=100_000_000 or (key=="rooms" and n!=int(n)) or (key in ("rent","area") and n<=0):
        raise ValueError(f"{key}: число вне допустимого диапазона")
    return n

def read_rentals(blob):
    if len(blob)>2_000_000:
        raise ValueError("Размер файла больше 2 МБ")
    reader=csv.DictReader(io.StringIO(blob.decode("utf-8-sig")))
    if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames) or not {"id","title","evidence"}.issubset(reader.fieldnames):
        raise ValueError("Нужны уникальные колонки id,title,evidence")
    if set(reader.fieldnames)-set(FIELDS):
        raise ValueError("Неизвестные колонки: "+", ".join(sorted(set(reader.fieldnames)-set(FIELDS))))
    rows=[];seen=set()
    for i,row in enumerate(reader,1):
        if i>100:
            raise ValueError("До 100 карточек за раз")
        if None in row:
            raise ValueError("Лишние значения в строке")
        def txt(key,limit=300):
            v=(row.get(key) or "").strip()
            if len(v)>limit:raise ValueError(f"{key}: значение слишком длинное")
            return v
        uid,title,evidence=txt("id"),txt("title"),txt("evidence",4000)
        if not uid or not title or not evidence:
            raise ValueError("Нужны id, заголовок и текст с указанными условиями")
        if uid in seen:
            raise ValueError("Повтор id: "+uid)
        seen.add(uid)
        term=txt("term").lower()
        kind=txt("source_kind").lower()
        if term not in ("","long_term","short_term") or kind not in ("","individual","category","manual","synthetic"):
            raise ValueError("Неизвестный срок или тип источника")
        url=txt("url",1500)
        if url:
            u=urlsplit(url)
            if u.scheme not in ("http","https") or not u.hostname or u.username or u.password:
                raise ValueError("URL должен быть обычной http(s)-ссылкой без учётных данных")
        low,high=_number(row,"walk_min"),_number(row,"walk_max")
        if low is not None and high is not None and low>high:
            raise ValueError("walk_min больше walk_max")
        rows.append(Rental(uid,title,txt("city"),_number(row,"rooms"),_number(row,"rent"),
                           _number(row,"area"),low,high,term,_number(row,"deposit"),
                           _number(row,"commission"),_number(row,"fees"),kind,url,evidence))
    if not rows:
        raise ValueError("Файл пуст")
    return rows

def compare(item,c):
    if min(c.max_rent,c.min_area,c.max_walk)<=0 or c.rooms<0 or int(c.rooms)!=c.rooms or not c.city.strip():
        raise ValueError("Некорректные критерии")
    hard=[]
    def record(label,known,passes,fact):
        hard.append((label,"pass" if known and passes else "fail" if known else "unknown",fact))
    record("Город",bool(item.city),item.city.casefold()==c.city.casefold(),item.city or "не указано")
    record("Комнат",item.rooms is not None,item.rooms==c.rooms,str(item.rooms) if item.rooms is not None else "не указано")
    record("Аренда",item.rent is not None,item.rent is not None and item.rent<=c.max_rent,
           f"{item.rent:g} ₽/мес." if item.rent is not None else "не подтверждена")
    record("Площадь",item.area is not None,item.area is not None and item.area>=c.min_area,
           f"{item.area:g} м²" if item.area is not None else "не указана")
    walk_fail=item.walk_min is not None and item.walk_min>c.max_walk
    walk_pass=item.walk_max is not None and item.walk_max<=c.max_walk
    walk_text="—"
    if item.walk_min is not None or item.walk_max is not None:
        walk_text=(f"{item.walk_min:g}" if item.walk_min is not None else "?")+"–"+(f"{item.walk_max:g}" if item.walk_max is not None else "?")+" мин пешком"
    record("Пешком до метро",walk_pass or walk_fail,walk_pass,walk_text)
    record("Срок",bool(item.term),item.term=="long_term",
           {"long_term":"долгосрок","short_term":"ограниченный короткий срок","":"не указан"}[item.term])
    if item.source_kind in ("","category"):
        hard.append(("Привязка записи","unknown","категория или тип источника не подтверждает отдельное объявление"))
    status="no_match" if any(h[1]=="fail" for h in hard) else "review" if any(h[1]=="unknown" for h in hard) else "match"
    monthly=None if item.rent is None or item.fees is None else item.rent+item.fees
    initial=None if monthly is None or item.deposit is None or item.commission is None else monthly+item.deposit+item.commission
    clamp=lambda x:max(0,min(1,x))
    points={
        "commission":None if item.commission is None else float(WEIGHTS["commission"] if item.commission==0 else 0),
        "monthly":None if monthly is None else WEIGHTS["monthly"]*clamp(1-monthly/c.max_rent),
        "initial":None if initial is None else WEIGHTS["initial"]*clamp(1-initial/(3*c.max_rent)),
        "area":None if item.area is None else WEIGHTS["area"]*clamp(item.area/(2*c.min_area)),
        "walk":None if item.walk_max is None else WEIGHTS["walk"]*clamp(1-item.walk_max/(2*c.max_walk)),
    }
    low=sum(v for v in points.values() if v is not None)
    # Unknown expenses are non-negative: known components give a lower bound on
    # actual cost, hence an upper bound on achievable affordability points.
    upper=dict(points)
    if upper["commission"] is None:upper["commission"]=WEIGHTS["commission"]
    if monthly is None:
        lower_cost=sum(x for x in (item.rent,item.fees) if x is not None)
        upper["monthly"]=WEIGHTS["monthly"]*clamp(1-lower_cost/c.max_rent)
    if initial is None:
        lower_cost=sum(x for x in (item.rent,item.fees,item.deposit,item.commission) if x is not None)
        upper["initial"]=WEIGHTS["initial"]*clamp(1-lower_cost/(3*c.max_rent))
    if upper["area"] is None:upper["area"]=WEIGHTS["area"]
    upper["walk"]=WEIGHTS["walk"]*clamp(1-(item.walk_min or 0)/(2*c.max_walk))
    high=max(low,sum(upper.values()))
    return Comparison(item,status,tuple(hard),points,low,high,monthly,initial)

def rank_rentals(items,criteria):
    order={"match":0,"review":1,"no_match":2}
    return sorted((compare(r,criteria) for r in items),
                  key=lambda r:(order[r.status],-r.score_min,r.score_max-r.score_min,r.item.id))

def export_reviewed(results,ids):
    buf=io.StringIO(newline="")
    writer=csv.writer(buf)
    writer.writerow(("id","title","status","points_lower","points_upper","monthly","initial","evidence","url"))
    def guarded(v):
        if v is None:return ""
        if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@","\t","\r","\n")):return "'"+v
        return v
    for r in results:
        if r.item.id in ids:
            writer.writerow([guarded(v) for v in (r.item.id,r.item.title,r.status,round(r.score_min,2),
                                                 round(r.score_max,2),r.monthly,r.initial,r.item.evidence,r.item.url)])
    return buf.getvalue().encode("utf-8-sig")
