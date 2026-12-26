"""Standalone trusted-source matching page, registered by app.py."""
from http.client import HTTPException
from csv import Error as CSVError
import re
import hashlib
import os
import streamlit as st
from leadgen.studio import parse_records, rank, reviewed_csv

DEMO = """title,text,url,source
Заявка на компрессор,Ищем винтовой компрессор на 15 кВт для цеха.,https://example.org/demo/1,Демо
Оборудование в наличии,Продаём винтовой компрессор на 15 кВт со склада.,https://example.org/demo/2,Демо
Помещение в аренду,Собственник сдаёт помещение с отдельным входом.,https://example.org/demo/3,Демо
Заявка арендатора,Компания ищет помещение под аптеку в аренду.,https://example.org/demo/4,Демо
Заявка на компрессор,Ищем винтовой компрессор на 15 кВт для цеха.,https://example.org/demo/1,Демо
"""
LABEL = {"match":"Подходит","candidate":"Совпадение по словам","uncertain":"Нужно проверить","no_match":"Не подходит"}

def plain_label(value):
    # Expander labels support Markdown images; a title must never fetch remote media.
    return re.sub(r"([^\w\s])", lambda m: "\\" + m[1], value)


def page_studio():
    st.title("Универсальный поиск")
    st.caption("Покупатели и продавцы, собственники и арендаторы, оборудование и услуги. Только по вашим источникам.")
    src = st.radio("Источник", ["Демо","Файл","Вручную"], horizontal=True)
    name = "input.csv"
    if src == "Демо":
        blob = DEMO.encode()
        st.caption("Учебные записи без реальных контактов.")
    elif src == "Файл":
        f = st.file_uploader("Разрешённая выгрузка: CSV или JSONL", type=["csv","jsonl"])
        st.caption("UTF-8; title и text обязательны, url и source необязательны. До 100 записей / 2 МБ.")
        st.download_button("Скачать пример CSV",DEMO.encode("utf-8-sig"),"example.csv","text/csv")
        if not f:
            return
        if f.size > 2_000_000:
            st.error("Файл больше 2 МБ")
            return
        blob, name = f.getvalue(), f.name
    else:
        import json
        title = st.text_input("Заголовок")
        desc = st.text_area("Текст, который вы вправе анализировать")
        url = st.text_input("Ссылка на источник (необязательно)")
        blob = json.dumps({"title":title,"text":desc,"url":url,"source":"Вручную"},ensure_ascii=False).encode()
        name = "manual.jsonl"
    task = st.text_input("Кого или что искать?", "Покупатель ищет компрессор")
    semantic = st.radio("Режим",["По словам","Локальная модель"],horizontal=True) == "Локальная модель"
    model = st.text_input("ID модели в локальном inference-сервере", os.getenv("STUDIO_MODEL","qwen/qwen3.5-9b")) if semantic else None
    side = None
    if semantic:
        side = {"Из запроса":None,"Покупатели / арендаторы":"demand","Продавцы / арендодатели":"supply","Информационный поиск":"either"}.get(
            st.selectbox("Чью сторону ищем?", ["Из запроса","Покупатели / арендаторы","Продавцы / арендодатели","Информационный поиск"]))
    endpoint = os.getenv("STUDIO_LOCAL_URL","http://127.0.0.1:1234/v1")
    if semantic:
        st.caption("Классификация выполняется локально. Модель не открывает ссылки и не вызывает инструменты.")
    fingerprint = hashlib.sha256(repr((src,name,blob,task,semantic,model,endpoint,side)).encode()).hexdigest()
    if st.session_state.get("studio_fp") != fingerprint:
        st.session_state.pop("studio_results", None)
        st.session_state.pop("studio_review", None)
        st.session_state["studio_fp"] = fingerprint
    if st.button("Подобрать",type="primary"):
        st.session_state.pop("studio_results",None)
        st.session_state.pop("studio_review",None)
        try:
            if semantic and not model.strip():
                raise ValueError("Укажите ID загруженной модели")
            items,dropped = parse_records(blob,name)
            if semantic and len(items) > 20:
                raise ValueError("Для локального inference разбейте файл на партии до 20 уникальных записей")
            with st.spinner("Сопоставляю с критерием…"):
                results = rank(items,task,model,endpoint,side=side)
            st.session_state["studio_results"] = (results,dropped)
        except (ValueError,OSError,HTTPException,CSVError) as exc:
            st.error(f"Не удалось обработать: {exc}")
    if "studio_results" not in st.session_state:
        return
    results,dropped = st.session_state["studio_results"]
    st.write(f"Записей: {len(results)} · удалено дублей: {dropped}")
    for r in results:
        with st.expander(f"{LABEL[r.verdict]} · {plain_label(r.item.title)}"):
            st.text(r.reason)
            if r.evidence:
                st.text("Цитата: "+r.evidence)
            st.text(r.item.text)
            if r.item.url:
                st.link_button("Открыть источник вручную",r.item.url)
    by_id = {r.item.uid:f"{r.item.title} · {r.item.source} · {LABEL[r.verdict]} ({r.item.uid[:6]})" for r in results}
    selected = st.multiselect("Проверил: включить в экспорт", list(by_id),
                              format_func=lambda i: by_id[i],key="studio_review")
    st.download_button("Скачать проверенные CSV",reviewed_csv(results,set(selected)),
                       "reviewed-leads.csv","text/csv",disabled=not selected)
