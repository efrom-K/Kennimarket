"""Manual, loopback-only simulation of a listing catalog and lead-review workflow."""
import hashlib
import os
from http.client import HTTPException

import streamlit as st

from leadgen.fixture_catalog import CATEGORIES, search, page, get_card, selected_records
from leadgen.studio import rank, reviewed_csv
from leadgen.studio_ui import LABEL


def page_fixture():
    st.title("Учебный каталог")
    st.caption("Локальная демонстрация. Все объявления вымышлены; внешние сайты не открываются.")
    state = st.session_state
    state.setdefault("fixture_page",1)
    state.setdefault("fixture_picks",[])
    state.setdefault("fixture_detail",None)

    def reset_nav():
        state.fixture_page = 1
        state.fixture_detail = None

    col1,col2=st.columns([2,1])
    with col1:
        query=st.text_input("Поиск по каталогу",key="fixture_query",on_change=reset_nav)
    with col2:
        category=st.selectbox("Категория",CATEGORIES,key="fixture_category",on_change=reset_nav)
    rows=search(query,category)
    cards,total=page(rows,state.fixture_page)
    a,b,c=st.columns([1,2,1])
    a.button("Назад",key="fixture_prev",disabled=state.fixture_page<=1,
             on_click=lambda: (state.update(fixture_page=state.fixture_page-1,fixture_detail=None)))
    b.write(f"Страница {state.fixture_page} из {total} · {len(rows)} объявлений")
    c.button("Далее",key="fixture_next",disabled=state.fixture_page>=total,
             on_click=lambda: (state.update(fixture_page=state.fixture_page+1,fixture_detail=None)))
    for card in cards:
        with st.container(border=True):
            left,right=st.columns([4,1])
            left.write(card.title)
            left.caption(card.category)
            right.button("Открыть",key="fixture_open_"+card.id,
                         on_click=lambda cid=card.id:state.update(fixture_detail=cid))
    if not cards:
        st.info("В учебном каталоге нет совпадений по словам.")
    if state.fixture_detail is not None:
        card=get_card(state.fixture_detail)
        st.subheader(card.title)
        st.write(card.text)
        if card.id not in state.fixture_picks:
            st.button("Добавить в подборку",key="fixture_add",type="primary",
                      on_click=lambda:state.update(fixture_picks=state.fixture_picks+[card.id]))
        else:
            st.success("Карточка уже в подборке")
        st.button("Закрыть карточку",key="fixture_close",
                  on_click=lambda:state.update(fixture_detail=None))

    st.divider()
    st.subheader("Подборка для анализа")
    st.caption("Только карточки, которые вы сами открыли и добавили.")
    for cid in state.fixture_picks:
        col1,col2=st.columns([4,1])
        col1.text(get_card(cid).title+" · "+cid)
        col2.button("Убрать",key="fixture_remove_"+cid,
                    on_click=lambda id=cid:state.update(fixture_picks=[x for x in state.fixture_picks if x!=id]))
    if not state.fixture_picks:
        state.pop("fixture_results",None)
        state.pop("fixture_review",None)
        st.info("Откройте карточку и добавьте её в подборку.")
        return
    task=st.text_input("Что ищем в подборке?",value="Покупатели оборудования",key="fixture_task")
    semantic=st.radio("Метод анализа",["По словам","Локальная Qwen"],horizontal=True,key="fixture_mode")=="Локальная Qwen"
    model=os.getenv("STUDIO_MODEL","qwen/qwen3.5-9b") if semantic else None
    side=None
    if semantic:
        side={"Из запроса":None,"Покупатели / арендаторы":"demand","Продавцы / арендодатели":"supply","Информационный поиск":"either"}[
            st.selectbox("Чью сторону ищем?",["Из запроса","Покупатели / арендаторы","Продавцы / арендодатели","Информационный поиск"],
                         key="fixture_side")]
    endpoint=os.getenv("STUDIO_LOCAL_URL","http://127.0.0.1:1234/v1")
    if semantic:
        st.caption("Локальная модель: "+model+". Только анализ текста, без доступа к каталогу и навигации.")
    fp=hashlib.sha256(repr((state.fixture_picks,task,semantic,model,endpoint,side)).encode()).hexdigest()
    if state.get("fixture_fp")!=fp:
        state.pop("fixture_results",None)
        state.pop("fixture_review",None)
        state.fixture_fp=fp
    if st.button("Анализировать подборку",type="primary",key="fixture_run"):
        state.pop("fixture_results",None)
        state.pop("fixture_review",None)
        try:
            records,dropped=selected_records(state.fixture_picks)
            with st.spinner("Сопоставляю с критерием…"):
                results=rank(records,task,model,endpoint,side=side)
            state.fixture_results=(results,dropped)
        except (ValueError,OSError,HTTPException) as exc:
            st.error("Поиск не выполнен: "+str(exc))
    if "fixture_results" not in state:
        return
    results,dropped=state.fixture_results
    st.write(f"Уникальных записей: {len(results)} · удалено дублей: {dropped}")
    for result in results:
        with st.expander(LABEL[result.verdict]+" · "+result.item.title):
            st.text(result.reason)
            st.text(result.evidence)
            st.text(result.item.text)
    names={r.item.uid:r.item.title+" · "+LABEL[r.verdict] for r in results}
    selected=st.multiselect("Проверил: включить в экспорт",list(names),
                            format_func=names.__getitem__,key="fixture_review")
    st.download_button("Скачать проверенные CSV",reviewed_csv(results,set(selected)),
                       "fixture-reviewed.csv","text/csv",disabled=not selected)
