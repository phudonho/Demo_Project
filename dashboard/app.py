import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os

# ─── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Data Warehouse Visualizer",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;600;800&family=DM+Mono&display=swap');

  html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }

  .main { background: #0d0f14; }
  .block-container { padding: 1.5rem 2rem; max-width: 1400px; }

  /* Sidebar */
  section[data-testid="stSidebar"] {
    background: #13161e;
    border-right: 1px solid #252a38;
  }
  section[data-testid="stSidebar"] * { color: #e2e8f0 !important; }

  /* Headers */
  h1 { font-size: 1.4rem !important; font-weight: 800 !important; letter-spacing: 2px !important; }
  h2 { font-size: 1.1rem !important; font-weight: 700 !important; letter-spacing: 1px !important; }
  h3 { font-size: 0.85rem !important; font-weight: 700 !important; letter-spacing: 1.5px !important; text-transform: uppercase !important; color: #64748b !important; }

  /* Metric cards */
  [data-testid="metric-container"] {
    background: #1a1e2a;
    border: 1px solid #252a38;
    border-radius: 12px;
    padding: 1rem 1.2rem;
  }
  [data-testid="metric-container"] label { font-size: 0.7rem !important; font-weight: 700 !important; letter-spacing: 1.5px !important; text-transform: uppercase !important; color: #64748b !important; }
  [data-testid="metric-container"] [data-testid="stMetricValue"] { font-size: 1.6rem !important; font-weight: 800 !important; }

  /* Tabs */
  .stTabs [data-baseweb="tab-list"] { background: #13161e; border-radius: 8px; padding: 4px; gap: 4px; }
  .stTabs [data-baseweb="tab"] { background: transparent; color: #64748b; font-weight: 700; font-size: 0.75rem; letter-spacing: 1px; border-radius: 6px; }
  .stTabs [aria-selected="true"] { background: #1a1e2a !important; color: #e2e8f0 !important; }

  /* Selectbox, file uploader */
  .stSelectbox > div > div, .stMultiSelect > div > div {
    background: #1a1e2a !important;
    border: 1px solid #252a38 !important;
    border-radius: 8px !important;
    color: #e2e8f0 !important;
  }

  /* Divider */
  hr { border-color: #252a38; }

  /* File uploader */
  [data-testid="stFileUploader"] {
    border: 2px dashed #252a38;
    border-radius: 12px;
    background: #13161e;
  }
  [data-testid="stFileUploader"]:hover { border-color: #00e5ff44; }

  /* Dataframe */
  [data-testid="stDataFrame"] { border: 1px solid #252a38 !important; border-radius: 8px !important; }

  /* Badge-like success */
  .stSuccess { background: #00e5ff11 !important; border: 1px solid #00e5ff44 !important; border-radius: 8px !important; }

  /* Section title bar */
  .sec-title {
    display: flex; align-items: center; gap: 10px;
    margin-bottom: 0.5rem; margin-top: 0.25rem;
  }
  .sec-bar { width: 4px; height: 20px; background: linear-gradient(#00e5ff, #7c3aed); border-radius: 2px; }
</style>
""", unsafe_allow_html=True)

# ─── Plotly dark theme ────────────────────────────────────────────────────────
DARK     = "#0d0f14"
SURFACE  = "#13161e"
CARD     = "#1a1e2a"
BORDER   = "#252a38"
ACCENT   = "#00e5ff"
ACCENT2  = "#7c3aed"
ACCENT3  = "#f59e0b"
ACCENT4  = "#10b981"
TEXT     = "#e2e8f0"
MUTED    = "#64748b"
PALETTE  = [ACCENT, ACCENT2, ACCENT3, ACCENT4, "#f43f5e", "#3b82f6", "#ec4899"]

LAYOUT = dict(
    paper_bgcolor=CARD, plot_bgcolor=CARD,
    font=dict(family="DM Sans", color=TEXT, size=12),
    margin=dict(l=12, r=12, t=32, b=12),
    legend=dict(bgcolor=CARD, bordercolor=BORDER),
    xaxis=dict(gridcolor=BORDER, linecolor=BORDER, zerolinecolor=BORDER),
    yaxis=dict(gridcolor=BORDER, linecolor=BORDER, zerolinecolor=BORDER),
    colorway=PALETTE,
)

def fig_layout(fig, **kwargs):
    fig.update_layout(**{**LAYOUT, **kwargs})
    return fig

# ─── Schema detection ─────────────────────────────────────────────────────────
def detect_type(df):
    cols = [c.lower() for c in df.columns]
    if any(c.startswith("sls_") for c in cols):       return "sales"
    if any(c.startswith("cst_") for c in cols):       return "customers"
    if any(c.startswith("prd_") for c in cols):       return "products"
    if any(c in ("cntry", "country") for c in cols):  return "locations"
    if "gen" in cols and "bdate" in cols:              return "erp_customers"
    if "cat" in cols and "subcat" in cols:             return "categories"
    return "generic"

TYPE_META = {
    "sales":        ("📈", "SALES",        ACCENT),
    "customers":    ("👥", "CUSTOMERS",    ACCENT2),
    "products":     ("📦", "PRODUCTS",     ACCENT3),
    "locations":    ("🌍", "LOCATIONS",    ACCENT4),
    "erp_customers":("🧬", "ERP CUST",     "#f43f5e"),
    "categories":   ("🗂️",  "CATEGORIES",  "#3b82f6"),
    "generic":      ("📊", "DATA",         MUTED),
}

# ─── Parse date helper ────────────────────────────────────────────────────────
def parse_yyyymmdd(series):
    s = series.astype(str).str.strip()
    return pd.to_datetime(s, format="%Y%m%d", errors="coerce")

# ═══════════════════════════════════════════════════════════════════════════════
# VIEWS
# ═══════════════════════════════════════════════════════════════════════════════

def view_sales(df):
    df = df.copy()
    df["order_date"] = parse_yyyymmdd(df["sls_order_dt"])
    df["ship_date"]  = parse_yyyymmdd(df["sls_ship_dt"])
    df["year_month"] = df["order_date"].dt.to_period("M").astype(str)
    df["lag_days"]   = (df["ship_date"] - df["order_date"]).dt.days

    total_rev  = df["sls_sales"].sum()
    total_qty  = df["sls_quantity"].sum()
    total_ord  = df["sls_ord_num"].nunique()
    avg_order  = total_rev / total_ord if total_ord else 0

    # ── KPIs ──
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💰 Total Revenue",  f"${total_rev/1e6:.2f}M", f"{len(df):,} transactions")
    c2.metric("🧾 Unique Orders",  f"{total_ord:,}")
    c3.metric("📦 Units Sold",     f"{total_qty:,}")
    c4.metric("📊 Avg Order Value",f"${avg_order:,.0f}")

    st.divider()

    # ── Filters ──
    st.markdown("### 🔍 Filters")
    f1, f2 = st.columns(2)
    years = sorted(df["order_date"].dt.year.dropna().unique().astype(int).tolist())
    sel_years = f1.multiselect("Year", years, default=years[-3:] if len(years) >= 3 else years)
    top_n = f2.slider("Top N Products", 5, 30, 10)

    if sel_years:
        df = df[df["order_date"].dt.year.isin(sel_years)]

    st.divider()

    # ── Charts row 1 ──
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📈 Monthly Revenue Trend")
        trend = df.groupby("year_month")["sls_sales"].sum().reset_index()
        trend.columns = ["Month", "Revenue"]
        fig = px.area(trend, x="Month", y="Revenue",
                      color_discrete_sequence=[ACCENT],
                      labels={"Revenue": "Revenue ($)"})
        fig.update_traces(line_width=2, fillcolor="rgba(0,229,255,0.15)")
        fig_layout(fig)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown(f"### 🏆 Top {top_n} Products by Revenue")
        top_prd = df.groupby("sls_prd_key")["sls_sales"].sum().nlargest(top_n).reset_index()
        top_prd.columns = ["Product", "Revenue"]
        fig = px.bar(top_prd.sort_values("Revenue"), x="Revenue", y="Product",
                     orientation="h", color="Revenue",
                     color_continuous_scale=[[0, ACCENT2], [1, ACCENT]])
        fig.update_coloraxes(showscale=False)
        fig_layout(fig)
        st.plotly_chart(fig, use_container_width=True)

    # ── Charts row 2 ──
    col3, col4 = st.columns(2)

    with col3:
        st.markdown("### 📦 Quantity Distribution")
        qty_dist = df["sls_quantity"].value_counts().sort_index().reset_index()
        qty_dist.columns = ["Quantity", "Count"]
        fig = px.bar(qty_dist, x="Quantity", y="Count",
                     color_discrete_sequence=[ACCENT3])
        fig_layout(fig)
        st.plotly_chart(fig, use_container_width=True)

    with col4:
        st.markdown("### 🚚 Shipping Lag (days)")
        lags = df["lag_days"].dropna()
        lags = lags[(lags >= 0) & (lags < 60)]
        fig = px.histogram(lags, nbins=30, color_discrete_sequence=[ACCENT4],
                           labels={"value": "Days", "count": "Orders"})
        fig_layout(fig)
        st.plotly_chart(fig, use_container_width=True)

    # ── Revenue by year ──
    st.markdown("### 📅 Revenue by Year")
    yearly = df.groupby(df["order_date"].dt.year)["sls_sales"].sum().reset_index()
    yearly.columns = ["Year", "Revenue"]
    fig = px.bar(yearly, x="Year", y="Revenue",
                 color_discrete_sequence=[ACCENT2],
                 text_auto=".2s")
    fig_layout(fig)
    st.plotly_chart(fig, use_container_width=True)


def view_customers(df):
    total = len(df)

    gender_col  = "cst_gndr"   if "cst_gndr"   in df.columns else None
    status_col  = "cst_marital_status" if "cst_marital_status" in df.columns else None
    date_col    = "cst_create_date"    if "cst_create_date"    in df.columns else None

    c1, c2, c3 = st.columns(3)
    c1.metric("👥 Total Customers", f"{total:,}")
    c2.metric("♂️ Male",   f'{(df[gender_col].str.strip().str.upper()=="M").sum():,}' if gender_col else "—")
    c3.metric("♀️ Female", f'{(df[gender_col].str.strip().str.upper()=="F").sum():,}' if gender_col else "—")

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### ⚧ Gender Distribution")
        if gender_col:
            g = df[gender_col].str.strip().str.upper().map({"M": "Male", "F": "Female"}).fillna("n/a")
            fig = px.pie(g.value_counts().reset_index(), values="count", names=gender_col,
                         color_discrete_sequence=PALETTE, hole=0.45)
            fig_layout(fig)
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("### 💍 Marital Status")
        if status_col:
            ms = df[status_col].str.strip().map({"S": "Single", "M": "Married"}).fillna("Other")
            fig = px.pie(ms.value_counts().reset_index(), values="count", names=status_col,
                         color_discrete_sequence=PALETTE[2:], hole=0.45)
            fig_layout(fig)
            st.plotly_chart(fig, use_container_width=True)

    if date_col:
        st.markdown("### 📅 Customer Cohort by Year")
        df["year"] = pd.to_datetime(df[date_col], errors="coerce").dt.year
        cohort = df["year"].value_counts().sort_index().reset_index()
        cohort.columns = ["Year", "Count"]
        fig = px.bar(cohort, x="Year", y="Count",
                     color_discrete_sequence=[ACCENT], text_auto=True)
        fig_layout(fig)
        st.plotly_chart(fig, use_container_width=True)


def view_products(df):
    total    = len(df)
    no_cost  = (df["prd_cost"].isna() | (df["prd_cost"] == 0)).sum() if "prd_cost" in df.columns else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("📦 Total Products", f"{total:,}")
    c2.metric("💲 Has Price",      f"{total - no_cost:,}")
    c3.metric("❓ No Price Data",  f"{no_cost:,}")

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 🏷️ Product Lines")
        if "prd_line" in df.columns:
            lines = df["prd_line"].str.strip().value_counts().reset_index()
            lines.columns = ["Line", "Count"]
            fig = px.pie(lines, values="Count", names="Line",
                         color_discrete_sequence=PALETTE, hole=0.4)
            fig_layout(fig)
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("### 💰 Top Products by Cost")
        if "prd_cost" in df.columns and "prd_nm" in df.columns:
            top = df[df["prd_cost"] > 0].nlargest(15, "prd_cost")[["prd_nm", "prd_cost"]]
            top.columns = ["Product", "Cost"]
            fig = px.bar(top.sort_values("Cost"), x="Cost", y="Product",
                         orientation="h", color="Cost",
                         color_continuous_scale=[[0, ACCENT2], [1, ACCENT3]])
            fig.update_coloraxes(showscale=False)
            fig_layout(fig)
            st.plotly_chart(fig, use_container_width=True)

    if "prd_start_dt" in df.columns:
        st.markdown("### 📅 Product Launches by Year")
        df["launch_year"] = pd.to_datetime(df["prd_start_dt"], errors="coerce").dt.year
        launches = df["launch_year"].value_counts().sort_index().reset_index()
        launches.columns = ["Year", "Count"]
        fig = px.bar(launches, x="Year", y="Count",
                     color_discrete_sequence=[ACCENT4], text_auto=True)
        fig_layout(fig)
        st.plotly_chart(fig, use_container_width=True)


def view_locations(df):
    cntry_col = "CNTRY" if "CNTRY" in df.columns else "country" if "country" in df.columns else df.columns[1]
    countries = df[cntry_col].value_counts().reset_index()
    countries.columns = ["Country", "Customers"]

    c1, c2, c3 = st.columns(3)
    c1.metric("🌍 Countries",     f"{len(countries):,}")
    c2.metric("👥 Total Records", f"{len(df):,}")
    c3.metric("🏆 Top Country",   f"{countries.iloc[0]['Country']} ({countries.iloc[0]['Customers']:,})")

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📊 Customers by Country")
        fig = px.bar(countries, x="Country", y="Customers",
                     color="Customers", color_continuous_scale=[[0, ACCENT2 + "88"], [1, ACCENT]],
                     text_auto=True)
        fig.update_coloraxes(showscale=False)
        fig_layout(fig)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("### 🥧 Distribution")
        fig = px.pie(countries, values="Customers", names="Country",
                     color_discrete_sequence=PALETTE, hole=0.4)
        fig_layout(fig)
        st.plotly_chart(fig, use_container_width=True)


def view_categories(df):
    st.markdown("### 🗂️ Category Overview")
    c1, c2 = st.columns(2)

    if "CAT" in df.columns:
        cats = df["CAT"].value_counts().reset_index()
        cats.columns = ["Category", "Count"]
        fig = px.bar(cats, x="Category", y="Count", color_discrete_sequence=[ACCENT], text_auto=True)
        fig_layout(fig)
        c1.plotly_chart(fig, use_container_width=True)

    if "SUBCAT" in df.columns:
        subs = df["SUBCAT"].value_counts().reset_index()
        subs.columns = ["Subcategory", "Count"]
        fig = px.bar(subs.head(15), x="Count", y="Subcategory", orientation="h",
                     color_discrete_sequence=[ACCENT3])
        fig_layout(fig)
        c2.plotly_chart(fig, use_container_width=True)

    if "MAINTENANCE" in df.columns:
        st.markdown("### 🔧 Maintenance Required")
        m = df["MAINTENANCE"].value_counts().reset_index()
        m.columns = ["Needs Maintenance", "Count"]
        fig = px.pie(m, values="Count", names="Needs Maintenance",
                     color_discrete_sequence=[ACCENT4, ACCENT2], hole=0.5)
        fig_layout(fig)
        st.plotly_chart(fig, use_container_width=True)


def view_generic(df):
    cols     = df.columns.tolist()
    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = df.select_dtypes(exclude="number").columns.tolist()

    c1, c2, c3 = st.columns(3)
    c1.metric("📋 Rows",    f"{len(df):,}")
    c2.metric("🔢 Columns", f"{len(cols):,}")
    c3.metric("📊 Numeric", f"{len(num_cols):,}")

    st.divider()
    st.markdown("### 🎛️ Custom Chart Builder")

    fc1, fc2, fc3, fc4 = st.columns(4)
    x_col     = fc1.selectbox("X axis (category)", cat_cols or cols, key="gx")
    y_col     = fc2.selectbox("Y axis (numeric)",  num_cols or cols, key="gy")
    chart_t   = fc3.selectbox("Chart type",        ["Bar", "Line", "Pie", "Scatter"], key="gc")
    agg_fn    = fc4.selectbox("Aggregate",         ["Sum", "Count", "Mean", "Max"], key="ga")

    agg_map = {"Sum": "sum", "Count": "count", "Mean": "mean", "Max": "max"}
    agg_df  = df.groupby(x_col)[y_col].agg(agg_map[agg_fn]).reset_index().sort_values(y_col, ascending=False).head(25)

    if chart_t == "Bar":
        fig = px.bar(agg_df, x=x_col, y=y_col, color_discrete_sequence=[ACCENT])
    elif chart_t == "Line":
        fig = px.line(agg_df.sort_values(x_col), x=x_col, y=y_col, markers=True, color_discrete_sequence=[ACCENT])
    elif chart_t == "Pie":
        fig = px.pie(agg_df, values=y_col, names=x_col, color_discrete_sequence=PALETTE, hole=0.4)
    else:
        fig = px.scatter(df.head(2000), x=x_col, y=y_col, color_discrete_sequence=[ACCENT], opacity=0.6)

    fig_layout(fig)
    st.plotly_chart(fig, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## ⬡ DWH Visualizer")
    st.markdown("---")

    # ── Upload section ──
    st.markdown("### 📂 Upload CSV Files")
    uploaded = st.file_uploader(
        "Drop your CSV files here",
        type=["csv"],
        accept_multiple_files=True,
        help="Upload any CSV from datasets/source_crm or datasets/source_erp",
        label_visibility="collapsed",
    )

    # ── Load presets from datasets folder ──
    DATASET_PATH = os.path.join(os.path.dirname(__file__), "datasets")
    preset_files = []
    if os.path.exists(DATASET_PATH):
        for root, _, files in os.walk(DATASET_PATH):
            for f in files:
                if f.endswith(".csv"):
                    preset_files.append(os.path.join(root, f))

    if preset_files:
        st.markdown("---")
        st.markdown("### 📁 Dataset Files")
        sel_presets = st.multiselect(
            "Or load from datasets/ folder",
            [os.path.basename(f) for f in preset_files],
            label_visibility="collapsed",
        )

    st.markdown("---")
    st.markdown("### 🏗️ Pipeline Layers")
    st.markdown("""
<div style='font-size:12px; color:#64748b; line-height:1.8'>
🥉 <span style='color:#f59e0b;font-weight:700'>BRONZE</span> — Raw ingestion<br>
🥈 <span style='color:#94a3b8;font-weight:700'>SILVER</span> — Cleaned data<br>
🥇 <span style='color:#f59e0b;font-weight:700'>GOLD</span> — Star Schema<br>
&nbsp;&nbsp;&nbsp;&nbsp;├ dim_customers<br>
&nbsp;&nbsp;&nbsp;&nbsp;├ dim_products<br>
&nbsp;&nbsp;&nbsp;&nbsp;└ fact_sales
</div>
""", unsafe_allow_html=True)

    st.markdown("---")
    st.caption("SQL Data Warehouse Project")

# ═══════════════════════════════════════════════════════════════════════════════
# MAIN CONTENT
# ═══════════════════════════════════════════════════════════════════════════════

# Collect dataframes
all_dfs = {}

# From uploaded files
if uploaded:
    for f in uploaded:
        try:
            df = pd.read_csv(f)
            all_dfs[f.name] = df
        except Exception as e:
            st.error(f"Error reading {f.name}: {e}")

# From preset folder
if preset_files and "sel_presets" in dir():
    for p in preset_files:
        if os.path.basename(p) in sel_presets and os.path.basename(p) not in all_dfs:
            try:
                all_dfs[os.path.basename(p)] = pd.read_csv(p)
            except Exception as e:
                st.error(f"Error loading {p}: {e}")

# ── No files state ──────────────────────────────────────────────────────────
if not all_dfs:
    st.markdown("""
<div style='text-align:center; padding: 80px 20px;'>
  <div style='font-size:64px; margin-bottom:16px'>📂</div>
  <h1 style='color:#e2e8f0; font-size:1.8rem !important; letter-spacing:2px'>DATA WAREHOUSE VISUALIZER</h1>
  <p style='color:#64748b; font-size:1rem; max-width:480px; margin:12px auto; line-height:1.8'>
    Upload CSV files from your pipeline to explore<br>
    Sales · Customers · Products · Locations
  </p>
  <div style='display:flex; gap:10px; justify-content:center; flex-wrap:wrap; margin-top:24px'>
    <span style='background:#00e5ff22; color:#00e5ff; border:1px solid #00e5ff44; border-radius:6px; padding:4px 12px; font-size:12px; font-weight:700'>📈 SALES</span>
    <span style='background:#7c3aed22; color:#7c3aed; border:1px solid #7c3aed44; border-radius:6px; padding:4px 12px; font-size:12px; font-weight:700'>👥 CUSTOMERS</span>
    <span style='background:#f59e0b22; color:#f59e0b; border:1px solid #f59e0b44; border-radius:6px; padding:4px 12px; font-size:12px; font-weight:700'>📦 PRODUCTS</span>
    <span style='background:#10b98122; color:#10b981; border:1px solid #10b98144; border-radius:6px; padding:4px 12px; font-size:12px; font-weight:700'>🌍 LOCATIONS</span>
  </div>
</div>
""", unsafe_allow_html=True)
    st.stop()

# ── File tabs ────────────────────────────────────────────────────────────────
file_names = list(all_dfs.keys())
tab_labels = []
for name in file_names:
    dtype = detect_type(all_dfs[name])
    icon  = TYPE_META[dtype][0]
    tab_labels.append(f"{icon} {name}")

tabs = st.tabs(tab_labels)

for i, (tab, name) in enumerate(zip(tabs, file_names)):
    with tab:
        df   = all_dfs[name]
        dtype = detect_type(df)
        icon, label, color = TYPE_META[dtype]

        # Header
        col_h, col_b = st.columns([3, 1])
        with col_h:
            st.markdown(f"## {icon} {name}")
            st.markdown(f"<span style='color:{MUTED};font-size:13px'>{len(df):,} rows · {len(df.columns)} columns · <span style='color:{color};font-weight:700'>{label}</span></span>", unsafe_allow_html=True)
        with col_b:
            csv_export = df.to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Export CSV", csv_export, file_name=f"export_{name}", mime="text/csv")

        st.divider()

        # Sub-tabs: Charts | Table | Info
        view_tab, table_tab, info_tab = st.tabs(["📊  CHARTS", "🗃️  TABLE", "ℹ️  INFO"])

        with view_tab:
            if dtype == "sales":         view_sales(df)
            elif dtype == "customers":   view_customers(df)
            elif dtype == "products":    view_products(df)
            elif dtype == "locations":   view_locations(df)
            elif dtype == "categories":  view_categories(df)
            else:                        view_generic(df)

        with table_tab:
            st.markdown("### 🗃️ Data Preview")
            n_rows = st.slider("Rows to show", 10, min(500, len(df)), 50, key=f"rows_{i}")
            st.dataframe(df.head(n_rows), use_container_width=True, height=420)

        with info_tab:
            st.markdown("### ℹ️ Column Info")
            info_df = pd.DataFrame({
                "Column":    df.columns,
                "Type":      df.dtypes.astype(str).values,
                "Non-Null":  df.notna().sum().values,
                "Null":      df.isna().sum().values,
                "Null %":    (df.isna().mean() * 100).round(1).astype(str).add(" %").values,
                "Unique":    df.nunique().values,
                "Sample":    [str(df[c].dropna().iloc[0]) if df[c].notna().any() else "—" for c in df.columns],
            })
            st.dataframe(info_df, use_container_width=True, hide_index=True)