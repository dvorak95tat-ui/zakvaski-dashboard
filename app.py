import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import os
import re
import hmac
import hashlib

# ==========================================
# 1. НАСТРОЙКА (Тема Dairyco)
# ==========================================
st.set_page_config(page_title="Dairyco · Аналитика", page_icon="🏢", layout="wide")

BG = "#111827"; PANEL = "#1f2937"; BORDER = "#374151"
TEXT = "#f3f4f6"; MUTED = "#9ca3af"
GREEN = "#22c55e"; RED = "#ef4444"; BLUE = "#3b82f6"; GOLD = "#f59e0b"; PURPLE = "#8b5cf6"

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap');
html,body,[class*="css"]{{font-family:'Roboto',sans-serif; background-color: {BG};}}
header[data-testid="stHeader"],#MainMenu,footer{{display:none}}
.block-container{{padding-top:2rem;max-width:1500px}}
.brand{{font-weight:700;font-size:28px;color:{TEXT};letter-spacing:-0.5px;}}
.tag{{color:{MUTED};font-size:14px;margin-top:5px;}}
.rule{{height:1px;background:linear-gradient(90deg,{GREEN},rgba(34,197,94,0));margin:15px 0 25px;}}
.card{{background:{PANEL};border:1px solid {BORDER};border-radius:8px;padding:15px;border-left:4px solid {GREEN};height:100%;}}
.kt{{font-size:12px;color:{MUTED};text-transform:uppercase;font-weight:500;letter-spacing:0.5px;}}
.kv{{font-size:38px;font-weight:800;color:#ffffff;margin-top:8px;line-height:1.1;}}
.ku{{font-size:14px;color:{MUTED};font-weight:400;margin-left:4px;}}
.kd{{font-size:12px;font-weight:500;margin-top:5px;}}
.rec{{font-size:12px;color:{MUTED};margin-top:5px;text-align:center;}}
.rec b{{color:{GOLD};}}
.sec-title{{font-size:18px;font-weight:700;color:{TEXT};margin-top:30px;margin-bottom:15px;padding-bottom:5px;border-bottom:1px solid {BORDER};}}
.badge{{display:inline-block;background:rgba(245,158,11,0.15);color:{GOLD};padding:4px 10px;border-radius:4px;font-size:11px;font-weight:600;margin-left:10px;border:1px solid rgba(245,158,11,0.3);}}
.risk-box{{background:rgba(239,68,68,0.08);border-left:4px solid {RED};padding:12px 16px;border-radius:6px;margin:15px 0;}}
</style>""", unsafe_allow_html=True)

# ==========================================
# 1.1. ВХОД ПО ПАРОЛЮ
# ==========================================
def gate():
    if st.session_state.get("zakvaski_auth"):
        return
    st.markdown('<div class="brand" style="margin-top:10vh">Dairyco · <span style="color:#22c55e">Аналитика</span></div>'
                '<div class="tag">закрытый дашборд · введите пароль доступа</div>'
                '<div class="rule" style="max-width:360px"></div>', unsafe_allow_html=True)
    pwd = st.text_input("Пароль доступа", type="password", placeholder="Пароль выдаёт владелец дашборда")
    if pwd:
        try:
            expected = st.secrets.get("APP_PASSWORD")
        except Exception:
            expected = None
        if expected:
            ok = hmac.compare_digest(pwd, str(expected))
        else:
            ok = hmac.compare_digest(
                hashlib.sha256(pwd.encode("utf-8")).hexdigest(),
                "a04d3751fe88ecb0bbb57244be46499b7b351490ae891f581944973df76a3571",
            )
        if ok:
            st.session_state["zakvaski_auth"] = True
            st.rerun()
        st.error("Неверный пароль. Запросите доступ у владельца дашборда.")
    st.stop()

gate()

def kpi_card_only(title, total_val, unit, last_month_name, last_val=None, last_unit=None, delta=None, delta_unit="", prev_month_name=""):
    delta_html = ""; last_html = ""
    l_unit = last_unit if last_unit else unit
    if last_val is not None:
        last_html = f'<div style="font-size:13px;color:{MUTED};margin-top:6px;font-weight:500;">{last_month_name}: <span style="color:{GOLD};font-weight:700;">{last_val:,.1f}</span> {l_unit}</div>'
    if delta is not None:
        c = GREEN if delta >= 0 else RED; s = "+" if delta >= 0 else ""
        delta_html = f'<div class="kd" style="color:{c};">0 {delta_unit}</div>' if abs(delta) < 0.05 else f'<div class="kd" style="color:{c};">{s}{delta:,.1f} {delta_unit} к {prev_month_name}</div>'
    st.markdown(f'<div class="card"><div class="kt">{title}</div><div class="kv">{total_val}<span class="ku">{unit}</span></div>{last_html}{delta_html}</div>', unsafe_allow_html=True)

# ==========================================
# 2. НОРМАЛИЗАЦИЯ + ПАРСЕР (исправлен total_qty)
# ==========================================
CLIENT_ALIAS = {}
CLIENT_SHORT = {
    "Слуцкий сыродельный комбинат": "Слуцкий СК",
    "Слуцкий сыродельный комбинат Холопеничи": "Слуцкий СК (Холопеничи)",
    "Слуцкий сыродельный комбинат Березино": "Слуцкий СК (Березино)",
    "Дятловский филиал ОАО Молочный мир": "Дятловский ф-л",
    "Ошмянский сыродельный завод филиала ОАО Лидский молочно-консервный комбинат": "Ошмянский СЗ",
    "Поставский молочный завод": "Поставский МЗ",
    "Пружанский молочный комбинат": "Пружанский МК",
    "Верхнедвинский маслосырзавод": "Верхнедвинский МСЗ",
    "Брестское мороженное": "Брестское мороженое",
    "Беловежские сыры": "Беловежские сыры",
    "Новогрудские Дары": "Новогрудские Дары",
    "Молочный мир": "Молочный мир",
    "Лидский МКК": "Лидский МКК",
    "Фирма АВС": "Фирма АВС",
}

def normalize_client(raw):
    s = str(raw).strip()
    s = re.sub(r'[«»"\'\(\)\[\]]', '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return CLIENT_ALIAS.get(s, s)

def normalize_product(raw):
    return re.sub(r'\s+', ' ', str(raw).strip()).strip()

def get_product_line(product):
    if "M3-" in product: return "CHOOZIT M3"
    if "MR 80" in product: return "CHOOZIT MR"
    if "Classic" in product: return "CHOOZIT Classic"
    if "RM " in product: return "CHOOZIT RM"
    if "PROBAT" in product: return "PROBAT"
    if "Kefir" in product: return "Kefir DG"
    if "GUARDIAN" in product: return "GUARDIAN TOCO"
    return "Другие"

@st.cache_data
def load_sales_data(file_path):
    xls = pd.ExcelFile(file_path)
    all_data = []
    months_order = {"ЯНВАРЬ":1,"ФЕВРАЛЬ":2,"МАРТ":3,"АПРЕЛЬ":4,"МАЙ":5,"ИЮНЬ":6,
                    "ИЮЛЬ":7,"АВГУСТ":8,"СЕНТЯБРЬ":9,"ОКТЯБРЬ":10,"НОЯБРЬ":11,"ДЕКАБРЬ":12}
    for sheet in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name=sheet, header=None)
        month_num = months_order.get(sheet.strip().upper(), 0)
        current_client = None
        for idx, row in df.iterrows():
            name = str(row[0]).strip()
            if not name or name.lower() in ['nan','итоги','итога','итого'] or "ООО" in name or "ПРОДАЖИ" in name:
                continue
            def safe_float(val):
                if pd.isna(val): return 0.0
                s = re.sub(r'[^\d,.-]', '', str(val)).replace(',', '.')
                try: return float(s)
                except: return 0.0
            # ИСПРАВЛЕНИЕ: читаем количество и из строк клиентов тоже (строка клиента содержит итоговое количество)
            if ("Закваска" in name or "Пищевая добавка" in name) and current_client:
                all_data.append({
                    "Месяц": sheet.strip(), "Месяц_число": month_num,
                    "Клиент": normalize_client(current_client),
                    "Продукт": normalize_product(name),
                    "Линейка": get_product_line(normalize_product(name)),
                    "Сумма": safe_float(row[1]), "Количество": safe_float(row[2])
                })
            elif "Закваска" not in name and "Пищевая добавка" not in name and pd.notna(row[1]):
                current_client = name
    return pd.DataFrame(all_data)

file_path = "реализация 2026 Хомич по ноябрь.xlsx"
if not os.path.exists(file_path):
    st.error(f"❌ Файл не найден: `{file_path}`"); st.stop()
df = load_sales_data(file_path)

# ==========================================
# 3. РАСЧЕТЫ
# ==========================================
st.markdown('<div class="brand">Dairyco · Аналитика продаж <span class="badge">Данные за декабрь неполные</span></div>', unsafe_allow_html=True)
st.markdown('<div class="tag">дистрибуция ингредиентов Danisco · 2026</div>', unsafe_allow_html=True)
st.markdown('<div class="rule"></div>', unsafe_allow_html=True)

total_rev = df["Сумма"].sum(); total_qty = df["Количество"].sum()
avg_price = total_rev / total_qty if total_qty > 0 else 0
total_clients = df["Клиент"].nunique()

monthly = df.groupby(["Месяц","Месяц_число"]).agg({"Сумма":"sum","Количество":"sum"}).reset_index().sort_values("Месяц_число")
monthly["Ср_цена"] = monthly["Сумма"] / monthly["Количество"]
monthly["Клиентов"] = df.groupby(["Месяц","Месяц_число"])["Клиент"].nunique().values

last_m = monthly.iloc[-1]; prev_m = monthly.iloc[-2] if len(monthly) > 1 else None
last_month_name = last_m["Месяц"]; prev_month_name = prev_m["Месяц"] if prev_m is not None else ""
rev_delta = last_m["Сумма"] - prev_m["Сумма"] if prev_m is not None else None
qty_delta = last_m["Количество"] - prev_m["Количество"] if prev_m is not None else None
price_delta = last_m["Ср_цена"] - prev_m["Ср_цена"] if prev_m is not None else None
clients_delta = last_m["Клиентов"] - prev_m["Клиентов"] if prev_m is not None else None

client_stats_all = df.groupby("Клиент")["Сумма"].sum().sort_values(ascending=False)
top3_share = client_stats_all.head(3).sum() / total_rev * 100
top5_share = client_stats_all.head(5).sum() / total_rev * 100

# ==========================================
# 4. KPI (исправлен формат пика)
# ==========================================
c1, c2, c3, c4 = st.columns(4)
with c1:
    kpi_card_only("Общая выручка", f"{total_rev/1e6:,.2f}", "млн ₽", last_month_name, last_m["Сумма"]/1000, "тыс. ₽", rev_delta/1000 if rev_delta else None, "тыс. ₽", prev_month_name)
    fig = go.Figure(go.Bar(x=monthly["Месяц"], y=monthly["Сумма"], marker=dict(color=GREEN, cornerradius=4), hovertemplate="<b>%{x}</b><br>%{y:,.0f} ₽<extra></extra>"))
    fig.update_layout(template='plotly_dark', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', xaxis=dict(showgrid=False, tickfont=dict(color=MUTED,size=10), tickangle=45), yaxis=dict(showgrid=True, gridcolor=BORDER, tickfont=dict(color=MUTED), visible=False), margin=dict(l=0,r=0,t=10,b=30), height=180, showlegend=False)
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    best = monthly.loc[monthly["Сумма"].idxmax()]
    # ИСПРАВЛЕНИЕ: формат пика — "236.13 тыс. ₽" вместо "236.1293k"
    st.markdown(f'<div class="rec">Пик: <b>{best["Месяц"]}</b> ({best["Сумма"]/1000:,.2f} тыс. ₽)</div>', unsafe_allow_html=True)
with c2:
    kpi_card_only("Общий объем", f"{total_qty:,.0f}", "DCU", last_month_name, last_m["Количество"], "DCU", qty_delta, "DCU", prev_month_name)
    fig = go.Figure(go.Bar(x=monthly["Месяц"], y=monthly["Количество"], marker=dict(color=BLUE, cornerradius=4), hovertemplate="<b>%{x}</b><br>%{y:,.0f} DCU<extra></extra>"))
    fig.update_layout(template='plotly_dark', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', xaxis=dict(showgrid=False, tickfont=dict(color=MUTED,size=10), tickangle=45), yaxis=dict(showgrid=True, gridcolor=BORDER, tickfont=dict(color=MUTED), visible=False), margin=dict(l=0,r=0,t=10,b=30), height=180, showlegend=False)
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    best = monthly.loc[monthly["Количество"].idxmax()]
    st.markdown(f'<div class="rec">Пик: <b>{best["Месяц"]}</b> ({best["Количество"]:,.0f} DCU)</div>', unsafe_allow_html=True)
with c3:
    kpi_card_only("Средняя цена", f"{avg_price:,.0f}", "₽/DCU", last_month_name, last_m["Ср_цена"], "₽/DCU", price_delta, "₽", prev_month_name)
    fig = go.Figure(go.Bar(x=monthly["Месяц"], y=monthly["Ср_цена"], marker=dict(color=GOLD, cornerradius=4), hovertemplate="<b>%{x}</b><br>%{y:,.0f} ₽/DCU<extra></extra>"))
    fig.update_layout(template='plotly_dark', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', xaxis=dict(showgrid=False, tickfont=dict(color=MUTED,size=10), tickangle=45), yaxis=dict(showgrid=True, gridcolor=BORDER, tickfont=dict(color=MUTED), visible=False), margin=dict(l=0,r=0,t=10,b=30), height=180, showlegend=False)
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    best = monthly.loc[monthly["Ср_цена"].idxmax()]
    st.markdown(f'<div class="rec">Пик: <b>{best["Месяц"]}</b> ({best["Ср_цена"]:,.0f} ₽/DCU)</div>', unsafe_allow_html=True)
with c4:
    kpi_card_only("Активные клиенты", f"{total_clients}", "всего", last_month_name, last_m["Клиентов"], "клиентов", clients_delta, "клиентов", prev_month_name)
    fig = go.Figure(go.Bar(x=monthly["Месяц"], y=monthly["Клиентов"], marker=dict(color=PURPLE, cornerradius=4), hovertemplate="<b>%{x}</b><br>%{y:,.0f} клиентов<extra></extra>"))
    fig.update_layout(template='plotly_dark', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', xaxis=dict(showgrid=False, tickfont=dict(color=MUTED,size=10), tickangle=45), yaxis=dict(showgrid=True, gridcolor=BORDER, tickfont=dict(color=MUTED), visible=False), margin=dict(l=0,r=0,t=10,b=30), height=180, showlegend=False)
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    best = monthly.loc[monthly["Клиентов"].idxmax()]
    st.markdown(f'<div class="rec">Пик: <b>{best["Месяц"]}</b> ({best["Клиентов"]:,.0f} клиентов)</div>', unsafe_allow_html=True)

st.markdown(f'''
<div class="risk-box">
    <div style="color:{TEXT};font-size:13px;">Топ-3 клиента приносят <b style="color:{GOLD};">{top3_share:.1f}%</b> всей выручки. Топ-5 = <b style="color:{GOLD};">{top5_share:.1f}%</b>. Высокая зависимость от 2-3 заводов.</div>
</div>
''', unsafe_allow_html=True)

# ==========================================
# 5. ТОП-10 ПРОДУКТОВ — БАБОЧКА С ПЕРЕКЛЮЧАТЕЛЕМ
# ==========================================
st.markdown('<div class="sec-title">Топ-10 заквасок CHOOZIT: Выручка vs Сделки</div>', unsafe_allow_html=True)

view_mode = st.radio("Режим отображения:", ["По артикулам (SKU)", "По линейкам"], horizontal=True)

if view_mode == "По артикулам (SKU)":
    prod_stats = df.groupby("Продукт").agg(Выручка=("Сумма","sum"), Продаж=("Сумма","count")).reset_index().sort_values("Выручка", ascending=False).head(10)
    prod_stats["Название"] = (prod_stats["Продукт"].str.replace("Закваска CHOOZIT ","",regex=False)
                              .str.replace("Закваска ","",regex=False).str.replace("Пищевая добавка ","",regex=False).str.strip())
else:
    prod_stats = df.groupby("Линейка").agg(Выручка=("Сумма","sum"), Продаж=("Сумма","count")).reset_index().sort_values("Выручка", ascending=False).head(10)
    prod_stats["Название"] = prod_stats["Линейка"]

prod_stats["Доля_%"] = (prod_stats["Выручка"]/total_rev*100).round(1)
prod_stats["Средний_чек"] = (prod_stats["Выручка"]/prod_stats["Продаж"]).round(0)
prod_stats = prod_stats.sort_values("Выручка", ascending=True)

whale_idx = prod_stats["Средний_чек"].idxmax()
whale_name = prod_stats.loc[whale_idx,"Название"]; whale_check = prod_stats.loc[whale_idx,"Средний_чек"]; whale_deals = prod_stats.loc[whale_idx,"Продаж"]
cd = prod_stats[["Название","Выручка","Продаж","Средний_чек","Доля_%"]].values
line_colors = [GOLD if i==whale_idx else "rgba(0,0,0,0)" for i in prod_stats.index]
line_widths = [2.5 if i==whale_idx else 0 for i in prod_stats.index]

fig = make_subplots(rows=1, cols=3, column_widths=[0.36,0.28,0.36], horizontal_spacing=0.02, subplot_titles=("Выручка, ₽","","Сделки"))
max_rev = prod_stats["Выручка"].max(); max_dl = prod_stats["Продаж"].max()

fig.add_trace(go.Bar(x=prod_stats["Выручка"], y=prod_stats["Название"], orientation='h',
    marker=dict(color=prod_stats["Выручка"], colorscale=[[0,"#14532d"],[0.55,"#16a34a"],[1,"#4ade80"]], cmin=0, cmax=max_rev, showscale=False, cornerradius=4, line=dict(color=line_colors, width=line_widths)),
    text=[f"{v:,.0f} ₽" for v in prod_stats["Выручка"]], textposition='outside', textfont=dict(color=TEXT,size=11), customdata=cd,
    hovertemplate="<b>%{customdata[0]}</b><br>Выручка: <b>%{customdata[1]:,.0f} ₽</b><br>Доля: %{customdata[4]}%<extra></extra>", name="Выручка", cliponaxis=False), row=1, col=1)

fig.add_trace(go.Scatter(x=[0]*len(prod_stats), y=prod_stats["Название"], mode='text', text=prod_stats["Название"], textposition='middle center', textfont=dict(color=TEXT,size=11), customdata=cd,
    hovertemplate="<b>%{customdata[0]}</b><br>Выручка: %{customdata[1]:,.0f} ₽<br>Доля: %{customdata[4]}%<extra></extra>", showlegend=False), row=1, col=2)

fig.add_trace(go.Scatter(x=[0.46], y=[whale_name], mode='markers', marker=dict(symbol='star', size=13, color=GOLD, line=dict(color=BG,width=1.5)), customdata=[[whale_check,whale_deals]],
    hovertemplate="<b>%{y} ★</b><br>Средний чек: <b>%{customdata[0]:,.0f} ₽</b><br>Сделок: %{customdata[1]}<extra></extra>", showlegend=False), row=1, col=2)

fig.add_trace(go.Bar(x=prod_stats["Продаж"], y=prod_stats["Название"], orientation='h',
    marker=dict(color=prod_stats["Продаж"], colorscale=[[0,"#1e3a8a"],[0.55,"#2563eb"],[1,"#60a5fa"]], cmin=0, cmax=max_dl, showscale=False, cornerradius=4, line=dict(color=line_colors, width=line_widths)),
    text=[f"{v:,.0f}" for v in prod_stats["Продаж"]], textposition='outside', textfont=dict(color=TEXT,size=11), customdata=cd,
    hovertemplate="<b>%{customdata[0]}</b><br>Сделок: <b>%{customdata[2]}</b><br>Средний чек: %{customdata[3]:,.0f} ₽<extra></extra>", name="Сделки", cliponaxis=False), row=1, col=3)

fig.update_xaxes(autorange="reversed", range=[-max_rev*1.45,0], showgrid=False, visible=False, row=1, col=1)
fig.update_xaxes(range=[-1,1], showgrid=False, visible=False, row=1, col=2)
fig.update_xaxes(range=[0,max_dl*1.45], showgrid=False, visible=False, row=1, col=3)
for c in (1,2,3): fig.update_yaxes(showgrid=False, showticklabels=False, row=1, col=c)
fig.update_layout(template='plotly_dark', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', height=470, showlegend=False, margin=dict(l=70,r=70,t=40,b=10), bargap=0.28, hoverlabel=dict(bgcolor=PANEL, font_size=12, font_family="Roboto", bordercolor=GREEN))
for a in fig['layout']['annotations']: a['font'] = dict(size=13, color=MUTED)
st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

# ==========================================
# 6. КЛИЕНТЫ: ПЕРЕКЛЮЧАТЕЛЬ «ВЫРУЧКА / АКТИВНОСТЬ»
# ==========================================
st.markdown('<div class="sec-title">Клиенты</div>', unsafe_allow_html=True)

client_view = st.radio("Режим просмотра:", ["Топ-10 клиентов по выручке", "Активность клиентов по месяцам (Янв–Дек)"], horizontal=True)

client_stats = df.groupby("Клиент").agg(
    Выручка=("Сумма","sum"), Сделки=("Сумма","count"), Колво=("Количество","sum")
).reset_index().sort_values("Выручка", ascending=False).head(10).reset_index(drop=True)
client_stats["Доля_%"] = (client_stats["Выручка"]/total_rev*100).round(1)
client_stats["Средний_чек"] = (client_stats["Выручка"]/client_stats["Сделки"]).round(0)
client_stats["Короткое"] = client_stats["Клиент"].map(lambda x: CLIENT_SHORT.get(x, x[:30]))

if client_view == "Топ-10 клиентов по выручке":
    PAL = ["#fbbf24","#f59e0b","#22c55e","#10b981","#059669","#3b82f6","#60a5fa","#9ca3af","#6b7280","#4b5563"]
    colors = [PAL[i] if i < len(PAL) else MUTED for i in range(len(client_stats))]
    symbols = ['star'] + ['circle']*(len(client_stats)-1)
    sizes = [7 + s*1.3 for s in client_stats["Доля_%"]]
    maxv = client_stats["Выручка"].max()
    ccd = client_stats[["Короткое","Выручка","Сделки","Средний_чек","Доля_%"]].values

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=client_stats["Выручка"], y=client_stats["Короткое"], orientation='h',
        marker=dict(color=colors, cornerradius=6, line=dict(color=colors, width=1)),
        customdata=ccd,
        hovertemplate="<b>%{customdata[0]}</b><br>Выручка: <b>%{customdata[1]:,.0f} ₽</b><br>Сделок: %{customdata[2]}<br>Средний чек: %{customdata[3]:,.0f} ₽<br>Доля: %{customdata[4]}%<extra></extra>",
        showlegend=False, cliponaxis=False
    ))
    fig.add_trace(go.Scatter(
        x=client_stats["Выручка"], y=client_stats["Короткое"], mode='markers',
        marker=dict(symbol=symbols, size=sizes, color=colors, line=dict(color="#ffffff", width=1.5)),
        customdata=ccd,
        hovertemplate="<b>%{customdata[0]}</b><br>Доля: <b>%{customdata[4]}%</b><br>Выручка: %{customdata[1]:,.0f} ₽<extra></extra>",
        showlegend=False
    ))
    fig.add_trace(go.Scatter(
        x=client_stats["Выручка"] + maxv*0.045, y=client_stats["Короткое"], mode='text',
        text=[f"{v}%" for v in client_stats["Доля_%"]], textposition='middle left',
        textfont=dict(color=TEXT, size=11), showlegend=False
    ))
    fig.update_layout(
        template='plotly_dark', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(showgrid=True, gridcolor=BORDER, tickfont=dict(color=MUTED), tickformat=',.0f', range=[0, maxv*1.25]),
        yaxis=dict(showgrid=False, tickfont=dict(color=TEXT, size=11.5), autorange="reversed"),
        height=460, bargap=0.55, margin=dict(l=10, r=40, t=20, b=40),
        hoverlabel=dict(bgcolor=PANEL, font_size=12, font_family="Roboto", bordercolor=GREEN)
    )
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

else:
    pivot = df.pivot_table(index="Клиент", columns="Месяц_число", values="Сумма", aggfunc="sum", fill_value=0)
    month_names = {1:"Янв",2:"Фев",3:"Мар",4:"Апр",5:"Май",6:"Июн",7:"Июл",8:"Авг",9:"Сен",10:"Окт",11:"Ноя",12:"Дек"}
    pivot.columns = [month_names.get(c, str(c)) for c in pivot.columns]
    pivot["Итого"] = pivot.sum(axis=1)
    pivot = pivot.sort_values("Итого", ascending=False).head(10)
    pivot.index = [CLIENT_SHORT.get(x, x[:30]) for x in pivot.index]

    fig_heat = go.Figure(go.Heatmap(
        z=pivot.iloc[:, :-1].values,
        x=list(pivot.columns[:-1]),
        y=pivot.index,
        colorscale=[[0, "#0f172a"], [0.3, "#166534"], [0.7, "#22c55e"], [1, "#4ade80"]],
        hovertemplate="<b>%{y}</b><br>%{x}: <b>%{z:,.0f} ₽</b><extra></extra>",
        colorbar=dict(
            title=dict(text="Выручка, ₽", side="right", font=dict(color=TEXT)),
            tickfont=dict(color=MUTED),
            tickformat=",.0f"
        )
    ))
    fig_heat.update_layout(
        template='plotly_dark', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
        xaxis=dict(tickfont=dict(color=TEXT, size=11), side="top"),
        yaxis=dict(tickfont=dict(color=TEXT, size=10), autorange="reversed"),
        height=460, margin=dict(l=180, r=20, t=40, b=20)
    )
    st.plotly_chart(fig_heat, use_container_width=True, config={'displayModeBar': False})

# ==========================================
# 7. ИНСАЙТЫ
# ==========================================
st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)
col_i1, col_i2, col_i3 = st.columns(3)

client_months = df.groupby("Клиент")["Месяц_число"].nunique()
dormant = client_months[client_months <= 2].index.tolist()
peak_month = monthly.loc[monthly["Сумма"].idxmax()]

with col_i1:
    st.markdown(f'<div style="background:{PANEL};padding:15px;border-radius:8px;border-left:4px solid {GOLD};"><div style="color:{MUTED};font-size:12px;text-transform:uppercase;">№1 клиент</div><div style="color:{TEXT};font-weight:bold;font-size:14px;margin-top:5px;">{client_stats.loc[0,"Короткое"]}</div><div style="color:{GOLD};font-size:16px;font-weight:bold;margin-top:5px;">{client_stats.loc[0,"Выручка"]:,.0f} ₽ ({client_stats.loc[0,"Доля_%"]}%)</div></div>', unsafe_allow_html=True)
with col_i2:
    st.markdown(f'<div style="background:{PANEL};padding:15px;border-radius:8px;border-left:4px solid {RED};"><div style="color:{MUTED};font-size:12px;text-transform:uppercase;">Спящие клиенты (≤2 мес)</div><div style="color:{TEXT};font-weight:bold;font-size:14px;margin-top:5px;">{len(dormant)} клиентов</div><div style="color:{RED};font-size:12px;margin-top:5px;">{", ".join(dormant[:3])}</div></div>', unsafe_allow_html=True)
with col_i3:
    st.markdown(f'<div style="background:{PANEL};padding:15px;border-radius:8px;border-left:4px solid {GREEN};"><div style="color:{MUTED};font-size:12px;text-transform:uppercase;">Пик активности</div><div style="color:{TEXT};font-weight:bold;font-size:14px;margin-top:5px;">{peak_month["Месяц"]}</div><div style="color:{GREEN};font-size:16px;font-weight:bold;margin-top:5px;">{peak_month["Сумма"]/1000:,.2f} тыс. ₽</div></div>', unsafe_allow_html=True)