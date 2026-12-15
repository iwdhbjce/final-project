# -*- coding: utf-8 -*-
"""
经管实习直投雷达 —— 展示端（Streamlit）
依据《界面设计说明书_V1.0》实现：快照横幅 / 摘要指标条 / 省份-城市两级筛选 /
职能大类多选 / 截止筛选与排序 / 岗位卡片 / 职能与省份分布统计图
运行：streamlit run app.py
"""
import json
import sqlite3
import datetime as dt
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

from taxonomy import FUNC_TAXONOMY
from safe_markup import escape_html, is_web_url
from date_utils import deadline_sort_group, parse_iso_date, publication_date_label

st.set_page_config(page_title="经管实习直投雷达", page_icon="📡", layout="wide")

DB = Path(__file__).resolve().parent / "jobs.db"
TODAY = dt.date.today()

# ---------- 数据加载 ----------
@st.cache_data(ttl=600)
def load_jobs():
    if not DB.is_file():
        raise FileNotFoundError(f"岗位数据库不存在：{DB}")
    with sqlite3.connect(DB) as con:
        df = pd.read_sql_query(
            "SELECT * FROM jobs WHERE status IN ('展示中', '在招')", con)
    for col in ["func_tags", "cities", "provinces"]:
        df[col] = df[col].apply(json.loads)
    df["deadline_d"] = df["deadline"].apply(parse_iso_date)
    df["link_valid"] = pd.to_numeric(df["link_valid"], errors="coerce").fillna(0).astype(int)
    searchable = [
        "company", "title", "job_type", "func_raw", "func_tags",
        "cities_raw", "cities", "provinces", "city_str", "requirement",
    ]
    df["search_text"] = df[searchable].fillna("").astype(str).agg(" ".join, axis=1).str.casefold()
    return df

df_all = load_jobs()
IS_DEMO = bool(df_all["is_demo"].max()) if len(df_all) else True
EXTRACTED_AT = df_all["extracted_at"].iloc[0] if len(df_all) else TODAY.isoformat()

# ---------- 紧急度色阶（界面说明书 3.4） ----------
def urgency(d):
    if d is None:
        return "未注明截止", "neutral"
    days = (d - TODAY).days
    if days < 0:
        return f"已过期({days}天前)", "expired"
    if days <= 7:
        return f"剩 {days} 天", "red"
    if days <= 30:
        return f"剩 {days} 天", "orange"
    return f"剩 {days} 天", "neutral"

URGENCY_COLOR = {"red": "#D64541", "orange": "#E8A33D", "neutral": "#6B7280", "expired": "#9CA3AF"}
TYPE_COLOR = {"寒假实习": "#1E3A8A", "暑期实习": "#EA580C", "日常实习": "#16A34A", "校招": "#7C3AED"}
CAT_COLOR = {"券商": "#E3F0FF", "事务所": "#E0F7F7", "咨询": "#F1E8FF", "快消": "#FFF1E0",
             "银行": "#E4F7E4", "资管": "#FFF7D6", "互联网": "#DFF7EE", "国企": "#FBE5E5",
             "保险": "#F0E6FF", "制造业": "#EAEDF2", "物流": "#FFF0DB", "地产": "#F5E8E0"}

# ---------- 页头（界面说明书 3.2） ----------
banner = (f"⚠️ 当前为演示数据集（规则引擎抽取 · {escape_html(EXTRACTED_AT)}），岗位以企业官网为准"
          if IS_DEMO else
          f"岗位信息快照：{escape_html(EXTRACTED_AT)} · 招聘状态与具体条件请以企业官网为准")
st.markdown(
    f'<div style="background:#F3F4F6;padding:6px 14px;border-radius:6px;'
    f'color:#374151;font-size:13.5px">{banner}</div>', unsafe_allow_html=True)

st.title("经管实习直投雷达")
company_count = df_all["company"].nunique()
category_count = df_all["company_category"].nunique()
st.caption(f"{company_count} 家企业 · {category_count} 大类别岗位记录（含实习与校招）· 一站式筛选与官网投递")

# 最近未过期的截止日（全局，不受筛选影响）
upcoming_deadlines = df_all[df_all["deadline_d"].apply(
    lambda d: d is not None and d >= TODAY)]
if len(upcoming_deadlines):
    nxt = upcoming_deadlines.loc[upcoming_deadlines["deadline_d"].idxmin()]
    d, c = urgency(nxt["deadline_d"])
    nearest = f"{nxt['company']} · {nxt['title']}（{d}）"
else:
    nearest = "暂无未过期截止日期"
m1, m2, m3 = st.columns(3)
m1.metric("收录岗位记录", f"{len(df_all)} 条")
m2.metric("覆盖企业", f"{company_count} 家")
m3.metric("最近未过期截止", nearest)

st.divider()

# ---------- 侧边栏筛选（界面说明书 3.3） ----------
FUNC_CATS = list(FUNC_TAXONOMY.keys())

with st.sidebar:
    # 重置处理：必须在所有 widget 创建之前（Streamlit 状态安全模式）
    if st.session_state.pop("_do_reset", False):
        for c in FUNC_CATS:
            st.session_state[f"func_{c}"] = False
        st.session_state["prov"] = "全部"
        st.session_state["sel_cities"] = []
        st.session_state["sel_types"] = []
        st.session_state["kw"] = ""
        st.session_state["dl_mode"] = "不限"
        st.session_state["sort"] = "截止时间升序"
        st.session_state["page"] = 1
    if st.session_state.pop("_do_clear_func", False):
        for c in FUNC_CATS:
            st.session_state[f"func_{c}"] = False

    st.header("筛选")

    st.text_input(
        "关键词搜索",
        key="kw",
        placeholder="公司、岗位、城市或要求",
        help="搜索公司名、岗位名、城市、职能原文和任职要求",
    )

    # ① 省份-城市两级级联
    st.subheader("① 地域")
    all_provs = sorted({p for lst in df_all["provinces"] for p in lst if p not in ("多地",)})
    prov_options = ["全部"] + all_provs
    province = st.selectbox("省份", prov_options, key="prov")

    if province in ("全部",):
        city_options, city_disabled = [], True
        st.multiselect("城市", [], disabled=True,
                       help="选择省份后可筛选城市")
    else:
        prov_rows = df_all[df_all["provinces"].apply(lambda ps: province in ps)]
        city_options = sorted({c for lst in prov_rows["cities"] for c in lst if c not in ("多地", "全国")})
        # 省份切换时，清空不属于新省份的已选城市
        if st.session_state.get("sel_cities") and \
                any(c not in city_options for c in st.session_state["sel_cities"]):
            st.session_state["sel_cities"] = [c for c in st.session_state["sel_cities"] if c in city_options]
        st.multiselect("城市（仅选省 = 该省全部命中）", city_options, key="sel_cities")

    # ② 岗位类型（寒期/暑期/日常/校招，多选 OR）
    st.subheader("② 岗位类型")
    job_types = sorted({t for t in df_all["job_type"] if t})
    sel_types = st.multiselect("类型（不选 = 全部）", job_types, key="sel_types",
                               help="寒假实习含年审季批次；校招为全职批次（部分含实习考察）")

    # ③ 职能大类多选
    st.subheader("③ 职能大类")
    sel_funcs = [c for c in FUNC_CATS if st.checkbox(c, key=f"func_{c}")]
    if sel_funcs:
        if st.button(f"清空职能（已选 {len(sel_funcs)} 类）"):
            st.session_state["_do_clear_func"] = True
            st.rerun()

    # ③ 截止时间筛选
    st.subheader("④ 截止时间")
    deadline_mode = st.radio("范围", ["不限", "7 日内", "30 日内", "隐藏已截止"],
                             horizontal=True, key="dl_mode")

    # ④ 排序
    st.subheader("⑤ 排序")
    sort_mode = st.radio("排序方式", ["截止时间升序", "发布时间降序"],
                         key="sort", horizontal=True)

    # ⑤ 重置
    st.divider()
    if st.button("🔄 重置全部筛选", key="reset_all", width="stretch"):
        st.session_state["_do_reset"] = True
        st.rerun()
    if st.button("↻ 重新读取岗位数据", key="reload_data", width="stretch",
                 help="清除缓存并重新读取 jobs.db"):
        st.cache_data.clear()
        st.rerun()

# ---------- 筛选逻辑（界面说明书 3.3 命中规则） ----------
df = df_all.copy()

sel_cities = st.session_state.get("sel_cities", [])

if province != "全部":
    if sel_cities:
        # 选具体城市：城市命中，或为「多地」/「全国」批次（该省任何城市可见）
        df = df[df["cities"].apply(
            lambda cs: any(c in cs for c in sel_cities) or "多地" in cs or "全国" in cs)]
    else:
        df = df[df["provinces"].apply(lambda ps: province in ps)]

if sel_types:
    df = df[df["job_type"].isin(sel_types)]

keyword = st.session_state.get("kw", "").strip().casefold()
if keyword:
    df = df[df["search_text"].str.contains(keyword, regex=False, na=False)]

if sel_funcs:
    df = df[df["func_tags"].apply(lambda ts: any(t in sel_funcs for t in ts))]

if deadline_mode == "7 日内":
    df = df[df["deadline_d"].apply(lambda d: d is not None and 0 <= (d - TODAY).days <= 7)]
elif deadline_mode == "30 日内":
    df = df[df["deadline_d"].apply(lambda d: d is not None and 0 <= (d - TODAY).days <= 30)]
elif deadline_mode == "隐藏已截止":
    df = df[df["deadline_d"].apply(lambda d: d is None or (d - TODAY).days >= 0)]  # 保留未注明的

# 空结果兑底：pandas 空帧会丢列结构，用带列的空表保持后续渲染稳定
if df.empty:
    df = df_all.iloc[0:0].copy()

# 排序：截止升序（空截止置尾）
if sort_mode == "截止时间升序":
    df = df.assign(
        _deadline_group=df["deadline_d"].apply(lambda d: deadline_sort_group(d, TODAY)),
        _deadline_date=df["deadline_d"].apply(lambda d: d.toordinal() if d is not None else 0),
    ).sort_values(["_deadline_group", "_deadline_date"]).drop(
        columns=["_deadline_group", "_deadline_date"])
else:
    df = df.sort_values("published", ascending=False)

# 过滤摘要（侧栏顶部提示 —— 说明书 3.3①）
geo_desc = "全部" if province == "全部" else (province + (f"·{'+'.join(sel_cities)}" if sel_cities else "·全省"))
func_desc = f"{len(sel_funcs)} 职能类" if sel_funcs else "全部职能"
keyword_desc = " · 已启用关键词搜索" if keyword else ""
st.info(f"当前：{geo_desc} · {func_desc} · 截止{deadline_mode}{keyword_desc} · 共 **{len(df)}** 条")

# ---------- 岗位卡片列表（界面说明书 3.4） ----------
page_size = st.selectbox("每页", [20, 10, 50], index=0, key="page_size")
total_pages = max(1, -(-len(df) // page_size))
try:
    saved_page = int(st.session_state.get("page", 1))
except (TypeError, ValueError):
    saved_page = 1
st.session_state["page"] = min(max(saved_page, 1), total_pages)
page = st.number_input("页码", min_value=1, max_value=total_pages, key="page")
chunk = df.iloc[(page - 1) * page_size: page * page_size]

if len(chunk) == 0:
    st.warning("当前筛选无匹配岗位。试试扩大职能范围或换个省份，或一键重置筛选（左侧栏底部）。")
else:
    for _, j in chunk.iterrows():
        urg_txt, urg_c = urgency(j["deadline_d"])
        tags_html = "".join(
            f'<span style="background:#E8F0FE;color:#1F6FEB;padding:1px 8px;border-radius:10px;'
            f'font-size:12px;margin-right:4px">{escape_html(t)}</span>' for t in j["func_tags"]) or \
            '<span style="background:#F3F4F6;color:#6B7280;padding:1px 8px;border-radius:10px;font-size:12px">未分类</span>'
        dl_html = (f'<span style="color:{URGENCY_COLOR[urg_c]};font-weight:600">'
                   f'📅 截止 {escape_html(j["deadline"])}（{urg_txt}）</span>' if j["deadline_d"] is not None
                   else '<span style="color:#6B7280">📅 未注明截止日期（请以官网为准）</span>')
        merge_html = ""
        if pd.notna(j["merged_from"]) and str(j["merged_from"]).strip():
            merge_html = ('<div style="color:#9CA3AF;font-size:12px;margin-top:2px">'
                          f'↩ 合并来源：{escape_html(j["merged_from"])}</div>')
        safe_title = escape_html(j["title"])
        safe_company = escape_html(j["company"])
        safe_category = escape_html(j["company_category"])
        safe_type = escape_html(j.get("job_type", ""))
        safe_city = escape_html(j["city_str"])
        safe_requirement = escape_html(j["requirement"][:60])
        safe_published = escape_html(publication_date_label(j["published"], j["extracted_at"]))
        with st.container():
            st.markdown(
                f"""<div style="border:1px solid #E5E7EB;border-radius:8px;padding:12px 16px;margin-bottom:8px">
                <div style="display:flex;justify-content:space-between;align-items:baseline">
                    <span style="font-size:16px;font-weight:600">{safe_title}</span>
                    <span>{tags_html}</span>
                </div>
                <div style="color:#374151;font-size:14px;margin-top:4px">
                    {safe_company}
                    <span style="background:{CAT_COLOR.get(j['company_category'],'#F3F4F6')};
                    padding:1px 8px;border-radius:10px;font-size:12px">{safe_category}</span>
                    <span style="background:{TYPE_COLOR.get(j.get('job_type',''), '#F3F4F6')};color:#fff;
                    padding:1px 8px;border-radius:10px;font-size:12px">{safe_type}</span>
                    &nbsp;📍 {safe_city}
                </div>
                <div style="font-size:13.5px;margin-top:4px">{dl_html}
                    &nbsp;· {safe_published}</div>
                <div style="color:#6B7280;font-size:13.5px;margin-top:4px">
                    {safe_requirement}{"…" if len(j["requirement"]) > 60 else ""}</div>
                {merge_html}
                </div>""", unsafe_allow_html=True)
            c1, c2 = st.columns([3, 1])
            with c1:
                with st.expander("查看详情"):
                    st.markdown(f"**岗位名称**：{j['title']}")
                    st.markdown(f"**公司**：{j['company']}（{j['company_category']}）")
                    st.markdown(f"**职能原文**：{j['func_raw'] or '（无）'} → 标签：{('、'.join(j['func_tags']) or '未分类')}")
                    st.markdown(f"**地点**：{j['cities_raw']} → {j['city_str']}")
                    deadline_detail = j["deadline"] if j["deadline_d"] is not None else "未注明截止日期"
                    published_detail = publication_date_label(j["published"], j["extracted_at"])
                    st.markdown(f"**截止 / 日期**：{deadline_detail} / {published_detail}")
                    st.markdown(f"**任职要求**：{j['requirement']}")
                    st.markdown(f"**来源入口**：{j['source_url']}　抽取引擎：{j['extract_mode']}　快照日：{j['extracted_at']}")
                    if pd.notna(j["check_note"]) and str(j["check_note"]).strip() not in {"", "OK"}:
                        st.caption(f"链接与来源复核：{j['check_note']}")
            with c2:
                if j["link_valid"] and is_web_url(j["apply_url"]):
                    st.link_button(
                        "官网直投 ↗",
                        j["apply_url"],
                        key=f"apply_{j['job_id']}",
                    )
                else:
                    st.button("官网直投 ↗", disabled=True,
                              help="链接可能已失效，请前往企业官网首页查找该岗位",
                              key=f"unavailable_apply_{j['job_id']}")

# ---------- 统计区（界面说明书 3.5，与列表同源联动） ----------
st.divider()
with st.expander("📊 统计（随当前筛选联动）", expanded=False):
    if len(df):
        tag_rows = [{"职能标签": t} for ts in df["func_tags"] for t in ts] or [{"职能标签": "未分类"}]
        tag_df = pd.DataFrame(tag_rows)["职能标签"].value_counts().reset_index()
        tag_df.columns = ["职能标签", "岗位数"]
        g1, g2 = st.columns(2)
        with g1:
            fig = px.bar(tag_df.sort_values("岗位数"), x="岗位数", y="职能标签",
                         orientation="h", title="职能标签分布")
            fig.update_layout(height=380, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(
                fig,
                width="stretch",
                alt="当前筛选结果中各职能标签对应的岗位数量分布",
            )
        with g2:
            # 省份分布口径：按岗位数计，全国批次单列「全国」行（不拆 31 省重复计数）
            def prov_of(j):
                if "全国" in j["cities"]:
                    return ["全国（全国性批次）"]
                return [p for p in j["provinces"] if p != "多地"]
            prov_rows = pd.DataFrame([{"省份": p} for _, j in df.iterrows() for p in prov_of(j)])
            prov_df = prov_rows["省份"].value_counts().reset_index()
            prov_df.columns = ["省份", "岗位数"]
            fig2 = px.bar(prov_df.sort_values("岗位数"), x="岗位数", y="省份",
                          orientation="h", title="省份分布（按岗位数计）")
            fig2.update_layout(height=380, margin=dict(l=10, r=10, t=40, b=10))
            st.plotly_chart(
                fig2,
                width="stretch",
                alt="当前筛选结果中各省份和全国批次对应的岗位数量分布",
            )
    else:
        st.caption("当前筛选无数据")

# 页脚
st.caption("经管实习直投雷达 · 岗位状态和截止日期可能变化，请投递前以企业官网为准。")
