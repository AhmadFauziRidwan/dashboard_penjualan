"""Chat Your Dashboard - Streamlit rebuild of the Power BI dashboard (Task 11).

Dataset : pesanan e-commerce (20.848 order, Des 2023 - Nov 2025)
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
.serif {{ font-family: 'Instrument Serif', Georgia, serif; font-weight: 400; }}

/* hero */
.hero-label {{ color: {MUTED}; font-size: .95rem; margin-top: 1.4rem; }}
.hero-num {{ font-family: 'Instrument Serif', Georgia, serif; font-size: clamp(3.4rem, 6.4vw, 5.6rem);
  line-height: 1; color: {INK}; margin: .25rem 0 .9rem; white-space: nowrap; letter-spacing: -.01em; }}
.hero-num small {{ font-size: .42em; color: {GOLD}; margin-right: .25em; }}
.hero-note {{ color: #b6bccb; font-size: 1.04rem; line-height: 1.6; max-width: 62ch; }}
.hero-note b {{ color: {INK}; font-weight: 600; }}

/* strip */
.strip {{ display: grid; grid-template-columns: repeat(4, 1fr); margin: 2rem 0 .4rem;
  border-top: 1px solid {LINE}; border-bottom: 1px solid {LINE}; }}
.strip > div {{ padding: 1.05rem 1.4rem; border-left: 1px solid {LINE}; }}
.strip > div:first-child {{ border-left: 0; padding-left: 0; }}
.strip .l {{ color: {MUTED}; font-size: .82rem; }}
.strip .v {{ font-family: 'Instrument Serif', Georgia, serif; font-size: 2rem; margin-top: .1rem; white-space: nowrap; }}
.strip .s {{ color: {MUTED}; font-size: .76rem; }}

/* section */
.sec {{ margin: 2.6rem 0 .3rem; }}
.sec h3 {{ font-family: 'Instrument Serif', Georgia, serif; font-weight: 400; font-size: 1.85rem;
  margin: 0; color: {INK}; line-height: 1.2; }}
.sec p {{ color: {MUTED}; font-size: .88rem; margin: .25rem 0 0; }}
.mini {{ color: {INK}; font-weight: 600; font-size: .95rem; margin: 1.2rem 0 .7rem; }}

/* ranked bars (html) */
.rk {{ margin-bottom: .62rem; }}
.rk .t {{ display: flex; justify-content: space-between; gap: 1rem; font-size: .86rem; }}
.rk .t span:first-child {{ color: {INK}; }}
.rk .t span:last-child {{ color: {MUTED}; white-space: nowrap; font-variant-numeric: tabular-nums; }}
.rk .b {{ height: 4px; background: {LINE}; border-radius: 4px; margin-top: .28rem; overflow: hidden; }}
.rk .b i {{ display: block; height: 100%; background: {GOLD}; border-radius: 4px; }}

/* filter bar */
[data-baseweb="select"] > div {{ background: {SURFACE}; border-color: {LINE}; border-radius: 10px; }}
[data-testid="stMultiSelect"] label p {{ color: {MUTED}; font-size: .8rem; }}

/* chat */
.chat-head {{ font-family: 'Instrument Serif', Georgia, serif; font-size: 1.7rem; margin: 0; }}
.chat-sub {{ color: {MUTED}; font-size: .82rem; margin: .2rem 0 .8rem; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {SURFACE}; border: 1px solid {LINE} !important;
  border-radius: 16px; }}
[data-testid="stChatMessage"] {{ background: transparent; }}
[data-testid="stChatInput"] {{ border-radius: 12px; }}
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
            return pd.read_csv(p, parse_dates=["OrderDate"])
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
# 2. FILTER (Year, Kategori, Provinsi - sama seperti slicer Power BI)
# ----------------------------------------------------------------------------
st.markdown('<div class="brand">Laporan penjualan marketplace</div>', unsafe_allow_html=True)
fc1, fc2, fc3 = st.columns(3, gap="medium")
sel_year = fc1.multiselect("Tahun", sorted(df["Year"].unique()), placeholder="Semua tahun")
sel_cat = fc2.multiselect("Kategori produk", sorted(df["Kategori"].unique()), placeholder="Semua kategori")
sel_prov = fc3.multiselect("Provinsi", sorted(df["Provinsi"].dropna().unique()), placeholder="Semua provinsi")

f = df.copy()
if sel_year:
    f = f[f["Year"].isin(sel_year)]
if sel_cat:
    f = f[f["Kategori"].isin(sel_cat)]
if sel_prov:
    f = f[f["Provinsi"].isin(sel_prov)]

filter_text = (
    f"Year = {', '.join(map(str, sel_year)) or 'Semua'}; "
    f"Kategori = {', '.join(sel_cat) or 'Semua'}; "
    f"Provinsi = {', '.join(sel_prov) or 'Semua'}"
)
if f.empty:
    st.warning("Tidak ada order untuk kombinasi filter ini. Kurangi satu filter.")
    st.stop()

# ----------------------------------------------------------------------------
# 3. KPI  (definisi sama dengan card di Power BI)
# ----------------------------------------------------------------------------
total_sales = f["Total Pembayaran"].sum()        # Sum(Total Pembayaran)
total_qty = f["total_qty"].sum()                 # Sum(total_qty)
n_orders = f["order_id"].count()                 # Count(order_id)
avg_sales = f["Total Pembayaran"].mean()         # Average(Total Pembayaran)
cancel_rate = (f["Status_Final"] == "Batal").mean() * 100
filtered = len(f) != len(df)


def share(part: float, whole: float) -> str:
    return f"{pct(part / whole * 100)} dari seluruh data" if filtered else "Seluruh data"


# ----------------------------------------------------------------------------
# 4. AGREGAT UNTUK GRAFIK + KONTEKS CHATBOT
# ----------------------------------------------------------------------------
by_month = f.groupby("Bulan", as_index=False)["Total Pembayaran"].sum().sort_values("Bulan")
by_cat = (f.groupby("Kategori", as_index=False)["Total Pembayaran"].sum()
          .sort_values("Total Pembayaran", ascending=False))


def count_by(col: str) -> pd.DataFrame:
    return (f.groupby(col, as_index=False)["order_id"].count()
            .rename(columns={"order_id": "Jumlah Order"})
            .sort_values("Jumlah Order", ascending=False))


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
# 5. KOMPONEN TAMPILAN
# ----------------------------------------------------------------------------
def ranked(data: pd.DataFrame, label: str, value: str, n: int, other: bool = False) -> str:
    """Daftar peringkat dengan bar tipis (label langsung, tanpa legenda)."""
    d = data.head(n)
    rows = list(zip(d[label], d[value]))
    if other and len(data) > n:
        rows.append(("Lainnya", data[value].iloc[n:].sum()))
    total, top = data[value].sum(), max(v for _, v in rows)
    out = ""
    for name, v in rows:
        out += (f'<div class="rk"><div class="t"><span>{html.escape(str(name))}</span>'
                f'<span>{num(v)} &nbsp;·&nbsp; {pct(v / total * 100)}</span></div>'
                f'<div class="b"><i style="width:{v / top * 100:.1f}%"></i></div></div>')
    return out


def section(title: str, sub: str = "") -> None:
    st.markdown(f'<div class="sec"><h3>{title}</h3><p>{sub}</p></div>', unsafe_allow_html=True)


def style(fig: go.Figure, h: int = 320) -> go.Figure:
    fig.update_layout(
        height=h, margin=dict(l=4, r=8, t=8, b=4), showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Hanken Grotesk, sans-serif", color=MUTED, size=12),
        hoverlabel=dict(bgcolor="#1c2540", bordercolor=LINE, font=dict(color=INK)),
    )
    fig.update_xaxes(gridcolor=LINE, linecolor=LINE, zeroline=False, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=LINE, linecolor=LINE, zeroline=False, tickfont=dict(color=MUTED))
    return fig


PLOT_CFG = {"displayModeBar": False}

# ----------------------------------------------------------------------------
# 6. LAYOUT: konten utama (kiri) + panel chat tetap (kanan)
# ----------------------------------------------------------------------------
main, side = st.columns([7.2, 3], gap="large")

with main:
    top_cat, top_cat_sales = by_cat.iloc[0]["Kategori"], by_cat.iloc[0]["Total Pembayaran"]
    top_prov, top_prov_n = by_prov.iloc[0]["Provinsi"], by_prov.iloc[0]["Jumlah Order"]
    peak = by_month.loc[by_month["Total Pembayaran"].idxmax()]
    st.markdown(
        f'<div class="hero-label">Total penjualan</div>'
        f'<div class="hero-num"><small>Rp</small>{num(total_sales).replace(".", ".")}</div>'
        f'<div class="hero-note">Kategori <b>{html.escape(top_cat)}</b> memimpin dengan '
        f'{pct(top_cat_sales / total_sales * 100)} dari penjualan. Order terbanyak datang dari '
        f'<b>{html.escape(str(top_prov))}</b> ({num(top_prov_n)} order), dan penjualan bulanan tertinggi '
        f'tercatat pada <b>{month_label(peak["Bulan"])}</b> sebesar {rp(peak["Total Pembayaran"])}.</div>'
        f'<div class="strip">'
        f'<div><div class="l">Total quantity</div><div class="v">{num(total_qty)}</div><div class="s">{share(total_qty, df["total_qty"].sum())}</div></div>'
        f'<div><div class="l">Jumlah order</div><div class="v">{num(n_orders)}</div><div class="s">{share(n_orders, len(df))}</div></div>'
        f'<div><div class="l">Rata-rata per order</div><div class="v">{rp(avg_sales)}</div><div class="s">Average Sales</div></div>'
        f'<div><div class="l">Pesanan dibatalkan</div><div class="v">{pct(cancel_rate)}</div><div class="s">Status Batal</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    # --- waktu
    section(f"Puncak penjualan jatuh pada {month_label(peak['Bulan'])}",
            "Total penjualan per bulan dan per kuartal")
    t1, t2 = st.columns([2.2, 1], gap="large")
    labels = [month_label(m) for m in by_month["Bulan"]]
    fig = go.Figure(go.Scatter(
        x=labels, y=by_month["Total Pembayaran"], mode="lines",
        line=dict(color=GOLD, width=2.2, shape="spline", smoothing=0.6),
        fill="tozeroy", fillcolor="rgba(205,168,95,0.12)",
        hovertemplate="%{x}<br><b>Rp%{y:,.0f}</b><extra></extra>"))
    fig.add_trace(go.Scatter(
        x=[month_label(peak["Bulan"])], y=[peak["Total Pembayaran"]], mode="markers",
        marker=dict(size=10, color=GOLD, line=dict(color=BG, width=3)), hoverinfo="skip"))
    fig.update_xaxes(showgrid=False, nticks=8, tickangle=0)
    fig.update_yaxes(tickformat="~s", gridcolor=LINE)
    t1.plotly_chart(style(fig, 300), width="stretch", config=PLOT_CFG)
    q = by_quarter.assign(Periode=by_quarter["Quarter"] + " '" + (by_quarter["Year"] % 100).astype(str))
    fig = go.Figure(go.Bar(x=q["Periode"], y=q["Penjualan"],
                           marker=dict(color=GOLD, cornerradius=4),
                           hovertemplate="%{x}<br><b>Rp%{y:,.0f}</b><extra></extra>"))
    fig.update_xaxes(showgrid=False, tickangle=-90)
    fig.update_yaxes(tickformat="~s")
    t2.plotly_chart(style(fig, 300), width="stretch", config=PLOT_CFG)

    # --- produk & wilayah
    section(f"{html.escape(top_cat)} dan {html.escape(str(top_prov))} menjadi motor penjualan",
            "10 kategori dengan penjualan tertinggi dan 10 provinsi dengan order terbanyak")
    p1, p2 = st.columns(2, gap="large")
    with p1:
        st.markdown('<div class="mini">Kategori, total penjualan (Rp)</div>', unsafe_allow_html=True)
        c = by_cat.head(10).copy()
        c["Total Pembayaran"] = c["Total Pembayaran"].astype(float)
        st.markdown("".join(
            f'<div class="rk"><div class="t"><span>{html.escape(k)}</span><span>{rp(v)}</span></div>'
            f'<div class="b"><i style="width:{v / c["Total Pembayaran"].max() * 100:.1f}%"></i></div></div>'
            for k, v in zip(c["Kategori"], c["Total Pembayaran"])), unsafe_allow_html=True)
    with p2:
        st.markdown('<div class="mini">Provinsi, jumlah order</div>', unsafe_allow_html=True)
        st.markdown(ranked(by_prov, "Provinsi", "Jumlah Order", 10), unsafe_allow_html=True)

    # --- transaksi
    section("Cara pelanggan membayar dan menerima pesanan",
            "Metode pembayaran, opsi pengiriman, dan status pesanan (jumlah order)")
    x1, x2, x3 = st.columns(3, gap="large")
    with x1:
        st.markdown('<div class="mini">Metode pembayaran</div>', unsafe_allow_html=True)
        st.markdown(ranked(by_pay, "Metode Pembayaran", "Jumlah Order", 6, other=True), unsafe_allow_html=True)
    with x2:
        st.markdown('<div class="mini">Opsi pengiriman (5 teratas)</div>', unsafe_allow_html=True)
        st.markdown(ranked(by_ship, "Opsi Pengiriman", "Jumlah Order", 5), unsafe_allow_html=True)
    with x3:
        st.markdown('<div class="mini">Status pesanan</div>', unsafe_allow_html=True)
        st.markdown(ranked(by_status, "Status_Final", "Jumlah Order", 6), unsafe_allow_html=True)

    st.write("")
    with st.expander(f"Lihat detail pesanan ({num(n_orders)} order)"):
        cols = ["order_id", "OrderDate", "Kota/Kabupaten", "Kategori", "Status_Final",
                "Total Pembayaran", "total_qty"]
        st.dataframe(f[cols].sort_values("OrderDate", ascending=False), width="stretch",
                     hide_index=True, height=420)

# ----------------------------------------------------------------------------
# 7. CHATBOT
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
                    '<p class="chat-sub">Jawaban mengikuti filter di bagian atas. Ubah filter, '
                    "lalu tanyakan hal yang sama untuk membandingkan.</p>", unsafe_allow_html=True)
        if "chat" not in st.session_state:
            st.session_state.chat = []
        picked = None
        for i, s in enumerate(SUGGESTIONS):
            if st.button(s, key=f"sg{i}", width="stretch"):
                picked = s
        box = st.container(height=330, border=False)
        with box:
            for m in st.session_state.chat:
                with st.chat_message(m["role"]):
                    st.markdown(m["content"])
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
