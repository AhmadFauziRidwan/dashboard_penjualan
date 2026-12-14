"""Chat Your Dashboard - Streamlit rebuild of the Power BI dashboard (Task 11), versi interaktif.

Dataset : pesanan e-commerce (20.848 order, Des 2023 - Nov 2025)
Interaksi: filter, rentang bulan, pilihan ukuran, Top N, klik batang untuk memfilter,
           hover/zoom pada grafik, heatmap, dan chatbot.
Chatbot : LLM yang HANYA menjawab dari angka dashboard (sesuai filter aktif).
API key : dibaca dari st.secrets / environment variable. JANGAN ditulis di kode.
"""
import html
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Laporan Penjualan", page_icon="◆", layout="wide",
                   initial_sidebar_state="collapsed")

# ----------------------------------------------------------------------------
# 0. TEMA  (palet kategori sudah divalidasi: CVD, kontras, band lightness)
# ----------------------------------------------------------------------------
BG, SURFACE, LINE = "#0B101C", "#121929", "#222B42"
INK, MUTED, GOLD = "#EDEEF2", "#8A93A8", "#CDA85F"
GOLD_DIM = "rgba(205,168,95,0.28)"
CAT = ["#4F8FE6", "#E2784A", "#14AE96", "#C4902C", "#D2689F", "#8E86E8"]
OTHER = "#5B6478"

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600&family=Instrument+Serif:ital@0;1&display=swap');
.stApp, .stApp p, .stApp label, .stApp button, .stApp input, .stApp textarea,
.stApp li, .stApp span:not([data-testid="stIconMaterial"]) {{ font-family: 'Hanken Grotesk', sans-serif; }}
.stApp {{ background:
    radial-gradient(900px 420px at 12% -6%, rgba(205,168,95,.10), transparent 60%),
    radial-gradient(700px 400px at 100% 0%, rgba(79,143,230,.07), transparent 60%), {BG};
  color: {INK}; }}
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{ display: none; }}
header[data-testid="stHeader"] {{ background: transparent; height: 0; }}
.block-container {{ padding: 2.2rem 2.6rem 3rem; max-width: 1360px; }}

.brand {{ color: {GOLD}; font-size: .82rem; letter-spacing: .14em; text-transform: uppercase; }}
.hero-label {{ color: {MUTED}; font-size: .95rem; margin-top: 1.2rem; }}
.hero-num {{ font-family: 'Instrument Serif', Georgia, serif; font-size: clamp(3.4rem, 6.4vw, 5.6rem);
  line-height: 1; color: {INK}; margin: .25rem 0 .9rem; white-space: nowrap; letter-spacing: -.01em; }}
.hero-num small {{ font-size: .42em; color: {GOLD}; margin-right: .25em; }}
.hero-note {{ color: #b6bccb; font-size: 1.04rem; line-height: 1.6; max-width: 62ch; }}
.hero-note b {{ color: {INK}; font-weight: 600; }}

.strip {{ display: grid; grid-template-columns: repeat(4, 1fr); margin: 2rem 0 .4rem;
  border-top: 1px solid {LINE}; border-bottom: 1px solid {LINE}; }}
.strip > div {{ padding: 1.05rem 1.4rem; border-left: 1px solid {LINE}; }}
.strip > div:first-child {{ border-left: 0; padding-left: 0; }}
.strip .l {{ color: {MUTED}; font-size: .82rem; }}
.strip .v {{ font-family: 'Instrument Serif', Georgia, serif; font-size: 2rem; margin-top: .1rem; white-space: nowrap; }}
.strip .s {{ color: {MUTED}; font-size: .76rem; }}

.sec {{ margin: 2.4rem 0 .3rem; }}
.sec h3 {{ font-family: 'Instrument Serif', Georgia, serif; font-weight: 400; font-size: 1.85rem;
  margin: 0; color: {INK}; line-height: 1.2; }}
.sec p {{ color: {MUTED}; font-size: .88rem; margin: .25rem 0 0; }}
.mini {{ color: {INK}; font-weight: 600; font-size: .95rem; margin: .9rem 0 .1rem; }}
.hint {{ color: {MUTED}; font-size: .78rem; margin: 0 0 .2rem; }}
.chip {{ display: inline-block; border: 1px solid {LINE}; color: {MUTED}; background: {SURFACE};
  border-radius: 999px; padding: .2rem .8rem; font-size: .78rem; margin: 0 .4rem .4rem 0; }}
.chip b {{ color: {INK}; font-weight: 500; }}

[data-baseweb="select"] > div {{ background: {SURFACE}; border-color: {LINE}; border-radius: 10px; }}
[data-testid="stMultiSelect"] label p, [data-testid="stSlider"] label p,
[data-testid="stWidgetLabel"] p {{ color: {MUTED}; font-size: .8rem; }}
[data-testid="stSegmentedControl"] button {{ border-color: {LINE}; }}

.chat-head {{ font-family: 'Instrument Serif', Georgia, serif; font-size: 1.7rem; margin: 0; }}
.chat-sub {{ color: {MUTED}; font-size: .82rem; margin: .2rem 0 .8rem; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {SURFACE}; border: 1px solid {LINE} !important;
  border-radius: 16px; }}
[data-testid="stChatMessage"] {{ background: transparent; }}
.stButton > button {{ background: transparent; color: {INK}; border: 1px solid {LINE};
  border-radius: 999px; font-size: .8rem; padding: .25rem .8rem; text-align: left; }}
.stButton > button:hover {{ border-color: {GOLD}; color: {GOLD}; }}
div[data-testid="stColumn"]:has(.chat-anchor) {{ position: sticky; top: 1.2rem; align-self: flex-start; }}
[data-testid="stExpander"] {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 12px; }}
</style>
""",
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# 1. DATA
# ----------------------------------------------------------------------------


@st.cache_data
def load_data() -> pd.DataFrame:
    base = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(base, "orders.csv"), os.path.join(base, "data", "orders.csv")):
        if os.path.exists(p):
            d = pd.read_csv(p, parse_dates=["OrderDate"])
            d["Periode"] = d["Quarter"] + " '" + (d["Year"] % 100).astype(str)
            d["PeriodeKey"] = d["Year"] * 10 + d["Quarter"].str[1].astype(int)
            return d
    raise FileNotFoundError("orders.csv tidak ditemukan di repo")


df = load_data()
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def rp(x: float) -> str:
    return f"Rp{x:,.0f}".replace(",", ".")


def num(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def pct(x: float) -> str:
    return f"{x:.1f}%".replace(".", ",")


def month_label(ym: str) -> str:
    y, m = ym.split("-")
    return f"{BULAN[int(m) - 1]} {y}"


# ----------------------------------------------------------------------------
# 2. STATE: klik pada grafik -> mengisi filter (diterapkan SEBELUM widget dibuat)
# ----------------------------------------------------------------------------
if "reset" not in st.session_state:
    st.session_state.reset = 0
for _k in ("kat", "prov"):
    _pend = st.session_state.pop(f"pend_{_k}", None)
    if _pend is not None:
        st.session_state[f"f_{_k}"] = _pend

months = sorted(df["Bulan"].unique())

# ----------------------------------------------------------------------------
# 3. KONTROL (filter, rentang bulan, ukuran, Top N)
# ----------------------------------------------------------------------------
st.markdown('<div class="brand">Laporan penjualan marketplace</div>', unsafe_allow_html=True)
fc1, fc2, fc3 = st.columns(3, gap="medium")
sel_year = fc1.multiselect("Tahun", sorted(df["Year"].unique()), placeholder="Semua tahun", key="f_year")
sel_cat = fc2.multiselect("Kategori produk", sorted(df["Kategori"].unique()),
                          placeholder="Semua kategori", key="f_kat")
sel_prov = fc3.multiselect("Provinsi", sorted(df["Provinsi"].dropna().unique()),
                           placeholder="Semua provinsi", key="f_prov")

cc1, cc2, cc3 = st.columns([2.2, 1.6, 1.2], gap="medium")
lo, hi = cc1.select_slider("Rentang bulan", options=months, value=(months[0], months[-1]),
                           format_func=month_label)
metric = cc2.segmented_control("Ukur dengan", ["Penjualan", "Order", "Quantity"],
                               default="Penjualan", key="metric") or "Penjualan"
topn = cc3.slider("Tampilkan Top N", 5, 15, 10)


def apply(d: pd.DataFrame, skip: tuple = ()) -> pd.DataFrame:
    x = d[(d["Bulan"] >= lo) & (d["Bulan"] <= hi)]
    if sel_year and "year" not in skip:
        x = x[x["Year"].isin(sel_year)]
    if sel_cat and "kat" not in skip:
        x = x[x["Kategori"].isin(sel_cat)]
    if sel_prov and "prov" not in skip:
        x = x[x["Provinsi"].isin(sel_prov)]
    return x


f = apply(df)
full_range = (lo, hi) == (months[0], months[-1])
filter_text = (
    f"Year = {', '.join(map(str, sel_year)) or 'Semua'}; "
    f"Kategori = {', '.join(sel_cat) or 'Semua'}; "
    f"Provinsi = {', '.join(sel_prov) or 'Semua'}; "
    f"Rentang bulan = {'Semua' if full_range else month_label(lo) + ' s.d. ' + month_label(hi)}"
)
if f.empty:
    st.warning("Tidak ada order untuk kombinasi filter ini. Kurangi satu filter atau lebarkan rentang bulan.")
    st.stop()

# ----------------------------------------------------------------------------
# 4. KPI  (definisi sama dengan card di Power BI)
# ----------------------------------------------------------------------------
total_sales = f["Total Pembayaran"].sum()        # Sum(Total Pembayaran)
total_qty = f["total_qty"].sum()                 # Sum(total_qty)
n_orders = f["order_id"].count()                 # Count(order_id)
avg_sales = f["Total Pembayaran"].mean()         # Average(Total Pembayaran)
cancel_rate = (f["Status_Final"] == "Batal").mean() * 100
filtered = len(f) != len(df)

METRIC_COL = {"Penjualan": ("Total Pembayaran", "sum"), "Order": ("order_id", "count"),
              "Quantity": ("total_qty", "sum")}


def mfmt(v: float) -> str:
    return rp(v) if metric == "Penjualan" else num(v)


def agg(d: pd.DataFrame, by) -> pd.Series:
    col, fn = METRIC_COL[metric]
    return d.groupby(by)[col].agg(fn)


def share(part: float, whole: float) -> str:
    return f"{pct(part / whole * 100)} dari seluruh data" if filtered else "Seluruh data"


# ----------------------------------------------------------------------------
# 5. AGREGAT UNTUK KONTEKS CHATBOT (tetap sama: KPI + semua rincian)
# ----------------------------------------------------------------------------
def count_by(col: str) -> pd.DataFrame:
    return (f.groupby(col, as_index=False)["order_id"].count()
            .rename(columns={"order_id": "Jumlah Order"})
            .sort_values("Jumlah Order", ascending=False))


by_month = f.groupby("Bulan", as_index=False)["Total Pembayaran"].sum().sort_values("Bulan")
by_cat = (f.groupby("Kategori", as_index=False)["Total Pembayaran"].sum()
          .sort_values("Total Pembayaran", ascending=False))
by_prov, by_pay = count_by("Provinsi"), count_by("Metode Pembayaran")
by_status, by_ship = count_by("Status_Final"), count_by("Opsi Pengiriman")
by_quarter = (f.groupby(["Year", "Quarter"], as_index=False)
              .agg(Penjualan=("Total Pembayaran", "sum"), Order=("order_id", "count")))


def md(table: pd.DataFrame, money_col: str | None = None) -> str:
    t = table.copy()
    if money_col:
        t[money_col] = t[money_col].map(rp)
    return t.to_csv(index=False, sep="|")


def build_context() -> str:
    """Ringkasan angka dashboard yang sedang tampil -> dikirim ke LLM."""
    return f"""DATA DASHBOARD (sesuai filter aktif)
Filter aktif: {filter_text}
Periode data: {f['OrderDate'].min().date()} s.d. {f['OrderDate'].max().date()}

KPI:
- Total Penjualan (sum Total Pembayaran): {rp(total_sales)}  (angka mentah {total_sales:.0f})
- Total Quantity: {num(total_qty)}
- Jumlah Order: {num(n_orders)}
- Average Sales (rata-rata Total Pembayaran per order): {rp(avg_sales)}

Penjualan per kategori (Rp), urut terbesar:
{md(by_cat, 'Total Pembayaran')}
Jumlah order per provinsi, urut terbanyak:
{by_prov.to_csv(index=False, sep='|')}
Jumlah order per metode pembayaran:
{by_pay.to_csv(index=False, sep='|')}
Jumlah order per status pesanan:
{by_status.to_csv(index=False, sep='|')}
Jumlah order per opsi pengiriman:
{by_ship.to_csv(index=False, sep='|')}
Penjualan per bulan (Rp):
{md(by_month, 'Total Pembayaran')}
Penjualan & order per kuartal:
{by_quarter.to_csv(index=False, sep='|')}
"""


# ----------------------------------------------------------------------------
# 6. KOMPONEN GRAFIK
# ----------------------------------------------------------------------------
CFG = {"displayModeBar": False}


def section(title: str, sub: str = "") -> None:
    st.markdown(f'<div class="sec"><h3>{title}</h3><p>{sub}</p></div>', unsafe_allow_html=True)


def style(fig: go.Figure, h: int = 320, legend: bool = False) -> go.Figure:
    fig.update_layout(
        height=h, margin=dict(l=4, r=8, t=8, b=4), showlegend=legend,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Hanken Grotesk, sans-serif", color=MUTED, size=12),
        hoverlabel=dict(bgcolor="#1c2540", bordercolor=LINE, font=dict(color=INK)),
        legend=dict(font=dict(color=INK), bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor=LINE, linecolor=LINE, zeroline=False, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=LINE, linecolor=LINE, zeroline=False, tickfont=dict(color=MUTED))
    return fig


def clickable_bar(series: pd.Series, selected: list, key: str, h: int = 380):
    """Bar horizontal yang bisa diklik. Mengembalikan kategori yang diklik (atau [])."""
    s = series.sort_values(ascending=False).head(topn).iloc[::-1]
    colors = [GOLD if (not selected or k in selected) else GOLD_DIM for k in s.index]
    fig = go.Figure(go.Bar(
        x=s.values, y=s.index, orientation="h",
        marker=dict(color=colors, cornerradius=4),
        hovertemplate="%{y}<br><b>" + ("Rp%{x:,.0f}" if metric == "Penjualan" else "%{x:,.0f}")
        + "</b><extra></extra>"))
    fig.update_yaxes(showgrid=False, automargin=True, tickfont=dict(color=INK, size=12))
    fig.update_xaxes(tickformat="~s")
    fig.update_layout(clickmode="event+select", dragmode=False)
    ev = st.plotly_chart(style(fig, h), width="stretch", config=CFG,
                         on_select="rerun", selection_mode="points", key=f"{key}_{st.session_state.reset}")
    pts = ev.selection.points if ev and ev.selection else []
    return sorted({p["y"] for p in pts if "y" in p})


def hover_bar(series: pd.Series, n: int, h: int = 280) -> go.Figure:
    s = series.sort_values(ascending=False).head(n).iloc[::-1]
    short = [k if len(k) <= 22 else k[:21] + "…" for k in s.index]
    fig = go.Figure(go.Bar(x=s.values, y=short, orientation="h", customdata=list(s.index),
                           marker=dict(color=GOLD, cornerradius=4),
                           hovertemplate="%{customdata}<br><b>%{x:,.0f} order</b><extra></extra>"))
    fig.update_yaxes(showgrid=False, automargin=True, tickfont=dict(color=INK, size=12))
    fig.update_xaxes(tickformat="~s", nticks=3, tickangle=0)
    fig.update_layout(dragmode=False)
    return style(fig, h)


# ----------------------------------------------------------------------------
# 7. LAYOUT: konten utama (kiri) + panel chat tetap (kanan)
# ----------------------------------------------------------------------------
main, side = st.columns([7.2, 3], gap="large")

with main:
    chips = "".join(f'<span class="chip">{k}: <b>{html.escape(v)}</b></span>' for k, v in [
        ("Tahun", ", ".join(map(str, sel_year)) or "Semua"),
        ("Kategori", ", ".join(sel_cat) or "Semua"),
        ("Provinsi", ", ".join(sel_prov) or "Semua"),
        ("Bulan", "Semua" if full_range else f"{month_label(lo)} - {month_label(hi)}"),
    ])
    top_cat, top_cat_sales = by_cat.iloc[0]["Kategori"], by_cat.iloc[0]["Total Pembayaran"]
    top_prov, top_prov_n = by_prov.iloc[0]["Provinsi"], by_prov.iloc[0]["Jumlah Order"]
    peak = by_month.loc[by_month["Total Pembayaran"].idxmax()]
    st.markdown(
        f'<div class="hero-label">Total penjualan</div>'
        f'<div class="hero-num"><small>Rp</small>{num(total_sales)}</div>'
        f'<div class="hero-note">Kategori <b>{html.escape(top_cat)}</b> memimpin dengan '
        f'{pct(top_cat_sales / total_sales * 100)} dari penjualan. Order terbanyak datang dari '
        f'<b>{html.escape(str(top_prov))}</b> ({num(top_prov_n)} order), dan penjualan bulanan tertinggi '
        f'tercatat pada <b>{month_label(peak["Bulan"])}</b> sebesar {rp(peak["Total Pembayaran"])}.</div>'
        f'<div style="margin-top:1rem">{chips}</div>'
        f'<div class="strip">'
        f'<div><div class="l">Total quantity</div><div class="v">{num(total_qty)}</div><div class="s">{share(total_qty, df["total_qty"].sum())}</div></div>'
        f'<div><div class="l">Jumlah order</div><div class="v">{num(n_orders)}</div><div class="s">{share(n_orders, len(df))}</div></div>'
        f'<div><div class="l">Rata-rata per order</div><div class="v">{rp(avg_sales)}</div><div class="s">Average Sales</div></div>'
        f'<div><div class="l">Pesanan dibatalkan</div><div class="v">{pct(cancel_rate)}</div><div class="s">Status Batal</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # --- waktu
    section(f"Tren {metric.lower()} dan puncaknya", "Arahkan kursor untuk detail. Drag untuk zoom, klik dua kali untuk kembali.")
    t1, t2 = st.columns([2.2, 1], gap="large")
    m = agg(f, "Bulan").sort_index()
    pk = m.idxmax()
    fig = go.Figure(go.Scatter(
        x=[month_label(k) for k in m.index], y=m.values, mode="lines+markers",
        line=dict(color=GOLD, width=2.4, shape="spline", smoothing=0.6),
        marker=dict(size=[11 if k == pk else 5 for k in m.index], color=GOLD,
                    line=dict(color=BG, width=2)),
        fill="tozeroy", fillcolor="rgba(205,168,95,0.12)",
        hovertemplate="%{x}<br><b>" + ("Rp%{y:,.0f}" if metric == "Penjualan" else "%{y:,.0f}") + "</b><extra></extra>"))
    fig.update_xaxes(showgrid=False, nticks=9)
    fig.update_yaxes(tickformat="~s")
    fig.update_layout(dragmode="zoom", hovermode="x")
    t1.plotly_chart(style(fig, 320), width="stretch", config=CFG)
    q = (f.groupby(["PeriodeKey", "Periode"])[METRIC_COL[metric][0]].agg(METRIC_COL[metric][1])
         .reset_index().sort_values("PeriodeKey"))
    colors = [GOLD if k == q.loc[q.iloc[:, 2].idxmax(), "PeriodeKey"] else GOLD_DIM for k in q["PeriodeKey"]]
    fig = go.Figure(go.Bar(x=q["Periode"], y=q.iloc[:, 2], marker=dict(color=colors, cornerradius=4),
                           hovertemplate="%{x}<br><b>%{y:,.0f}</b><extra></extra>"))
    fig.update_xaxes(showgrid=False, tickangle=-90, type="category")
    fig.update_yaxes(tickformat="~s")
    fig.update_layout(dragmode=False)
    t2.plotly_chart(style(fig, 320), width="stretch", config=CFG)

    # --- produk & wilayah (klik batang = filter)
    section("Klik batang untuk memfilter seluruh dashboard",
            f"Top {topn} berdasarkan {metric.lower()}. Batang yang diklik menjadi filter, dan angka di atas ikut berubah.")
    p1, p2 = st.columns(2, gap="large")
    with p1:
        st.markdown('<div class="mini">Kategori produk</div>', unsafe_allow_html=True)
        click_cat = clickable_bar(agg(apply(df, skip=("kat",)), "Kategori"), sel_cat, "cat")
    with p2:
        st.markdown('<div class="mini">Provinsi</div>', unsafe_allow_html=True)
        click_prov = clickable_bar(agg(apply(df, skip=("prov",)), "Provinsi"), sel_prov, "prov")

    # --- transaksi
    section("Cara pelanggan membayar dan menerima pesanan", "Jumlah order. Klik nama di legenda donat untuk menyembunyikan metode.")
    x1, x2, x3 = st.columns([1.15, 1, 1], gap="large")
    with x1:
        st.markdown('<div class="mini">Metode pembayaran</div>', unsafe_allow_html=True)
        top5 = by_pay.head(5)
        rest = by_pay["Jumlah Order"].iloc[5:].sum()
        labels = top5["Metode Pembayaran"].tolist() + (["Lainnya"] if rest else [])
        values = top5["Jumlah Order"].tolist() + ([rest] if rest else [])
        fig = go.Figure(go.Pie(
            labels=labels, values=values, hole=0.62, sort=False,
            marker=dict(colors=CAT[: len(top5)] + ([OTHER] if rest else []), line=dict(color=BG, width=2)),
            textinfo="none", pull=[0.02] * len(values),
            hovertemplate="%{label}<br><b>%{value:,} order</b> (%{percent})<extra></extra>"))
        fig.update_layout(legend=dict(orientation="h", y=-0.12, font=dict(size=11, color=INK)))
        st.plotly_chart(style(fig, 330, legend=True), width="stretch", config=CFG)
    with x2:
        st.markdown('<div class="mini">Opsi pengiriman (5 teratas)</div>', unsafe_allow_html=True)
        st.plotly_chart(hover_bar(by_ship.set_index("Opsi Pengiriman")["Jumlah Order"], 5, 330),
                        width="stretch", config=CFG)
    with x3:
        st.markdown('<div class="mini">Status pesanan</div>', unsafe_allow_html=True)
        st.plotly_chart(hover_bar(by_status.set_index("Status_Final")["Jumlah Order"], 6, 330),
                        width="stretch", config=CFG)

    # --- heatmap
    section("Kapan setiap kategori paling laku", f"{metric} per kategori dan kuartal. Makin terang, makin tinggi.")
    topcats = agg(f, "Kategori").sort_values(ascending=False).head(8).index.tolist()
    hm = (f[f["Kategori"].isin(topcats)]
          .groupby(["Kategori", "PeriodeKey", "Periode"])[METRIC_COL[metric][0]]
          .agg(METRIC_COL[metric][1]).reset_index())
    hm.columns = ["Kategori", "PeriodeKey", "Periode", "v"]
    piv = hm.pivot_table(index="Kategori", columns="Periode", values="v", fill_value=0)
    order_cols = hm.drop_duplicates("Periode").sort_values("PeriodeKey")["Periode"].tolist()
    piv = piv.reindex(index=topcats[::-1], columns=order_cols)
    fig = go.Figure(go.Heatmap(
        z=piv.values, x=piv.columns, y=piv.index, xgap=3, ygap=3,
        colorscale=[[0, "#1a2136"], [0.5, "#6b5a37"], [1, GOLD]], showscale=False,
        hovertemplate="%{y}<br>%{x}<br><b>%{z:,.0f}</b><extra></extra>"))
    fig.update_yaxes(showgrid=False, automargin=True, tickfont=dict(color=INK, size=12))
    fig.update_xaxes(showgrid=False, type="category")
    fig.update_layout(dragmode=False)
    st.plotly_chart(style(fig, max(170, 40 * len(topcats) + 70)), width="stretch", config=CFG)

    st.write("")
    with st.expander(f"Lihat detail pesanan ({num(n_orders)} order)"):
        cols = ["order_id", "OrderDate", "Kota/Kabupaten", "Kategori", "Status_Final",
                "Total Pembayaran", "total_qty"]
        st.dataframe(f[cols].sort_values("OrderDate", ascending=False), width="stretch",
                     hide_index=True, height=420)

# klik pada batang -> jadikan filter lalu jalankan ulang
if click_cat and click_cat != sorted(sel_cat):
    st.session_state.pend_kat = click_cat
    st.session_state.reset += 1
    st.rerun()
if click_prov and click_prov != sorted(sel_prov):
    st.session_state.pend_prov = click_prov
    st.session_state.reset += 1
    st.rerun()

# ----------------------------------------------------------------------------
# 8. CHATBOT
# ----------------------------------------------------------------------------
SYSTEM_PROMPT = """Kamu adalah asisten analitik untuk dashboard penjualan e-commerce.
Aturan:
1. Jawab HANYA berdasarkan 'DATA DASHBOARD' di bawah. Jangan mengarang angka.
2. Selalu sebutkan angka persis seperti di data dan filter yang sedang aktif.
3. Jika informasi tidak ada di data, katakan tidak tersedia di dashboard.
4. Jawab ringkas dalam Bahasa Indonesia.
"""


def get_secret(name: str, default: str = "") -> str:
    try:
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return os.environ.get(name, default)


def offline_answer(q: str) -> str:
    """Cadangan tanpa API key: jawab pertanyaan KPI sederhana langsung dari data."""
    ql = q.lower()
    if "average" in ql or "rata" in ql:
        return f"Average Sales = {rp(avg_sales)} (filter: {filter_text})."
    if "order" in ql and "provinsi" not in ql:
        return f"Jumlah Order = {num(n_orders)} (filter: {filter_text})."
    if "quantity" in ql or "qty" in ql or "unit" in ql:
        return f"Total Quantity = {num(total_qty)} (filter: {filter_text})."
    if "penjualan" in ql or "sales" in ql or "omzet" in ql or "revenue" in ql:
        return f"Total Penjualan = {rp(total_sales)} (filter: {filter_text})."
    return "Mode offline hanya menjawab KPI (penjualan, order, quantity, average). Isi API key untuk jawaban penuh."


def ask_llm(history: list[dict]) -> str:
    api_key = get_secret("LLM_API_KEY")
    if not api_key:
        return offline_answer(history[-1]["content"])
    from openai import OpenAI  # kompatibel Groq / DeepSeek / OpenAI / Gemini

    client = OpenAI(
        api_key=api_key,
        base_url=get_secret("LLM_BASE_URL", "https://api.groq.com/openai/v1"),
    )
    msgs = [{"role": "system", "content": SYSTEM_PROMPT + "\n" + build_context()}] + history
    resp = client.chat.completions.create(
        model=get_secret("LLM_MODEL", "llama-3.3-70b-versatile"),
        messages=msgs,
        temperature=0,
    )
    return resp.choices[0].message.content


SUGGESTIONS = ["Berapa total penjualan?", "Berapa jumlah order?",
               "Kategori apa yang penjualannya tertinggi?", "Provinsi mana yang ordernya terbanyak?"]

with side:
    st.markdown('<span class="chat-anchor"></span>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown('<p class="chat-head">Tanya angkanya</p>'
                    '<p class="chat-sub">Jawaban mengikuti semua filter, termasuk batang yang kamu klik. '
                    "Ubah filter, lalu tanyakan hal yang sama untuk membandingkan.</p>", unsafe_allow_html=True)
        if "chat" not in st.session_state:
            st.session_state.chat = []
        picked = None
        for i, s in enumerate(SUGGESTIONS):
            if st.button(s, key=f"sg{i}", width="stretch"):
                picked = s
        box = st.container(height=330, border=False)
        with box:
            for m_ in st.session_state.chat:
                with st.chat_message(m_["role"]):
                    st.markdown(m_["content"])
        prompt = st.chat_input("Tanya tentang data...") or picked
        if prompt:
            st.session_state.chat.append({"role": "user", "content": prompt})
            with box:
                with st.chat_message("user"):
                    st.markdown(prompt)
                with st.chat_message("assistant"):
                    try:
                        answer = ask_llm(st.session_state.chat)
                    except Exception as e:  # noqa: BLE001
                        answer = (f"Tidak bisa menghubungi LLM ({type(e).__name__}).\n\n"
                                  f"Detail: {getattr(e, 'body', None) or getattr(e, 'message', e)}\n\n"
                                  f"Model: {get_secret('LLM_MODEL', 'llama-3.3-70b-versatile')} | "
                                  f"Base URL: {get_secret('LLM_BASE_URL', 'https://api.groq.com/openai/v1')}")
                    st.markdown(answer)
            st.session_state.chat.append({"role": "assistant", "content": answer})
        with st.expander("Data yang dikirim ke chatbot"):
            st.code(build_context())
