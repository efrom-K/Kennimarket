"""Human-entered rental criteria and evidence comparison in the existing UI."""
import hashlib
import streamlit as st
from leadgen.rental_compare import Criteria, FIELDS, WEIGHTS, read_rentals, rank_rentals, export_reviewed
import csv
import io

def demo_csv():
    b=io.StringIO(newline="")
    w=csv.writer(b);w.writerow(FIELDS)
    w.writerows((
        ("S1","Учебный вариант А","Москва",1,72000,40,4,4,"long_term",72000,0,3500,"synthetic","","Вымышленный пример: 1 комната, 40 м², аренда 72000, 4 мин пешком, долгосрок, депозит 72000, комиссия 0, доплата 3500."),
        ("S2","Учебный вариант Б","Москва",1,65000,36,6,6,"long_term",65000,20000,0,"synthetic","","Вымышленный пример: 1 комната, 36 м², аренда 65000, 6 мин пешком, долгосрок, депозит 65000, комиссия 20000, доплаты 0."),
        ("S3","Учебный вариант В","Москва",1,"",45,2,2,"long_term","","","","synthetic","","Вымышленный пример: 1 комната, 45 м², 2 мин до метро, долгосрочная аренда. Цена и остальные условия не указаны."),
        ("S4","Учебный вариант Г","Москва",1,55000,30,3,3,"long_term",55000,0,0,"synthetic","","Вымышленный пример: 1 комната, 30 м², аренда 55000, 3 мин пешком, долгосрок, депозит 55000, комиссия и доплаты 0."),
    ))
    return b.getvalue().encode("utf-8-sig")

def money(x):
    return "не подтверждено" if x is None else f"{x:,.0f} ₽".replace(","," ")

def page_rentals():
    st.title("Сравнение аренды")
    st.caption("Жёсткие критерии, полная стоимость и прозрачные предпочтения. Только введённые вами данные; наличие и актуальность не проверяются.")
    a,b,c,d,e=st.columns(5)
    city=a.text_input("Город","Москва")
    rooms=b.number_input("Комнат",0,10,1)
    rent=c.number_input("Аренда до ₽/мес.",1000,10000000,75000,step=1000)
    area=d.number_input("Площадь от м²",1,1000,35)
    walk=e.number_input("До метро, мин пешком",1,120,10)
    st.caption("Обязательный срок — долгосрочная аренда. Пропуски не считаются нулями.")
    source=st.radio("Источник",["Учебный пример","CSV"],horizontal=True,key="rental_source")
    if source=="Учебный пример":
        blob=demo_csv()
    else:
        f=st.file_uploader("CSV с указанными в источнике условиями",type=["csv"],key="rental_file")
        st.download_button("Скачать образец",demo_csv(),"rental-example.csv","text/csv")
        st.caption("Пустое поле = неизвестно; ноль = явно указано «нет». walk_min/walk_max — интервал именно пешком. long_term/short_term; category/individual/manual — тип ссылки. Не переносите цену из другой карточки.")
        if not f:return
        blob=f.getvalue()
    fp=hashlib.sha256(repr((blob,city,rooms,rent,area,walk,source)).encode()).hexdigest()
    state=st.session_state
    if state.get("rental_fp")!=fp:
        state.pop("rental_results",None)
        state.pop("rental_review",None)
        state.rental_fp=fp
    if st.button("Сравнить",type="primary",key="rental_run"):
        try:state.rental_results=rank_rentals(read_rentals(blob),Criteria(city,rooms,rent,area,walk))
        except (ValueError,csv.Error) as exc:st.error("Не удалось сравнить: "+str(exc))
    if "rental_results" not in state:return
    results=state.rental_results
    statuses={"match":"Все указанные требования совпали","review":"Нужна проверка","no_match":"Не подходит"}
    st.caption("Сначала совпавшие требования, затем неполные данные, затем отклонённые. Балл — интервал: минимум по подтверждённым условиям, максимум с неизвестными; не прогноз качества или актуальности.")
    with st.expander("Как начисляются баллы"):
        st.write("30 — отсутствие комиссии; до 25 — низкая полная месячная стоимость относительно лимита; до 15 — низкая начальная стоимость относительно трёх месячных лимитов; до 15 — большая площадь (до удвоенного минимума); до 15 — короткая прогулка (плавно до удвоенного лимита).")
        st.caption("Месячная стоимость = аренда + обязательные доплаты; начальная = месячная + депозит + комиссия. Если неизвестен компонент, сумма не вычисляется.")
    for r in results:
        with st.container(border=True):
            st.text(r.item.title+" · "+r.item.id)
            st.write(statuses[r.status]+f" · {r.score_min:.1f}–{r.score_max:.1f} / 100 баллов")
            st.text("Месяц: "+money(r.monthly)+" | При въезде: "+money(r.initial))
            with st.expander("Критерии и исходные условия"):
                st.dataframe([{"Критерий":label,"Статус":{"pass":"Да","fail":"Нет","unknown":"Неизвестно"}[status],"Условие":fact} for label,status,fact in r.hard],hide_index=True)
                st.text(r.item.evidence)
                if r.item.url:st.link_button("Открыть источник вручную",r.item.url)
    names={r.item.id:r.item.title+" · "+statuses[r.status] for r in results}
    selected=st.multiselect("Проверил: включить в экспорт",list(names),format_func=names.__getitem__,key="rental_review")
    st.download_button("Скачать проверенные CSV",export_reviewed(results,set(selected)),"rental-reviewed.csv","text/csv",disabled=not selected)
