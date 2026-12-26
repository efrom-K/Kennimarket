"""Self-contained synthetic catalog. No network navigation, URLs, or external inputs."""
from dataclasses import dataclass
import json

from leadgen.studio import parse_records

PAGE_SIZE = 3

@dataclass(frozen=True)
class Card:
    id: str
    category: str
    title: str
    text: str

CARDS = (
    Card("f01", "Оборудование", "Компрессор 15 кВт", "Цех ищет винтовой компрессор 15 кВт для покупки."),
    Card("f02", "Недвижимость", "Аптека ищет помещение", "Компания ищет под аптеку помещение 120 м² в центре Москвы в аренду."),
    Card("f03", "Услуги", "Бухгалтерское сопровождение", "Производитель ищет подрядчика на бухгалтерское сопровождение."),
    Card("f04", "Оборудование", "Компрессоры в наличии", "Поставщик продаёт винтовые компрессоры."),
    Card("f05", "Недвижимость", "Помещение в центре", "Я собственник, сдаю помещение 100 м² в центре Москвы."),
    Card("f06", "Услуги", "Бухгалтерия для бизнеса", "Компания предлагает бухгалтерское сопровождение предприятиям."),
    Card("f07", "Недвижимость", "Склад под аренду", "Я брокер, представляю собственника склада 600 м²."),
    Card("f08", "Оборудование", "Промышленный принтер", "Типография купит промышленный принтер для этикеток."),
    Card("f09", "Недвижимость", "Нужен склад", "Логистическая компания ищет склад в аренду на окраине Москвы."),
    Card("f10", "Оборудование", "Компрессор 15 кВт", "Цех ищет винтовой компрессор 15 кВт для покупки."),
)
CATEGORIES = ("Все", "Недвижимость", "Оборудование", "Услуги")
_BY_ID = {card.id: card for card in CARDS}

def get_card(card_id):
    return _BY_ID[card_id]

def search(query="", category="Все"):
    if category not in CATEGORIES:
        raise ValueError("Неизвестная категория")
    words = query.casefold().split()
    return tuple(card for card in CARDS
                 if (category == "Все" or card.category == category)
                 and all(word in (card.title + " " + card.text).casefold() for word in words))

def page(cards, number):
    pages = max(1, (len(cards)+PAGE_SIZE-1)//PAGE_SIZE)
    if not isinstance(number, int) or not 1 <= number <= pages:
        raise ValueError("Нет такой страницы учебного каталога")
    start = (number-1)*PAGE_SIZE
    return cards[start:start+PAGE_SIZE], pages

def selected_records(ids):
    # This converter accepts only internal fixture identifiers, not URLs or input markup.
    rows = []
    for key in ids:
        card = get_card(key)
        rows.append(json.dumps(dict(title=card.title,text=card.text,source="Учебный каталог: "+card.category),ensure_ascii=False))
    return parse_records("\n".join(rows).encode(),"fixture.jsonl")
