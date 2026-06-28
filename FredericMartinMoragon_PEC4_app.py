import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(
    page_title="Idealista Dashboard",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Estilos ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .kpi-card {
        background: white;
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 1px 4px rgba(0,0,0,.1);
        text-align: center;
    }
    .kpi-label { font-size: 13px; color: #888; margin-bottom: 4px; }
    .kpi-value { font-size: 26px; font-weight: 700; color: #1a3c5e; }
    .block-container { padding-top: 1.5rem; }
</style>
""", unsafe_allow_html=True)


# ── Carga de datos ────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv(
        "./BDD_PEC4/FredericMartinMoragon_BBDD.csv",
        low_memory=False
    )
    df.drop(columns=["Unnamed: 0.1", "Unnamed: 0"], inplace=True, errors="ignore")

    for col in ["price", "size", "rooms", "bathrooms", "numPhotos", "priceByArea"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["exterior"] = df["exterior"].astype(str).str.lower().isin(["true", "1"])
    df["hasLift"]  = df["hasLift"].astype(str).str.lower().isin(["true", "1"])

    df = df.drop_duplicates(subset=["propertyCode"])
    df = df.dropna(subset=["price", "size", "rooms", "bathrooms"])

    # Eliminar outliers IQR
    for col in ["price", "size", "rooms", "bathrooms"]:
        Q1, Q3 = df[col].quantile(0.25), df[col].quantile(0.75)
        IQR = Q3 - Q1
        df = df[(df[col] >= Q1 - 1.5 * IQR) & (df[col] <= Q3 + 1.5 * IQR)]

    df["price"]      = df["price"].astype(int)
    df["size"]       = df["size"].astype(int)
    df["rooms"]      = df["rooms"].astype(int)
    df["bathrooms"]  = df["bathrooms"].astype(int)
    df["priceByArea"] = df["priceByArea"].fillna(0).astype(int)

    return df.reset_index(drop=True)


df = load_data()


# ── Sidebar — Filtros ─────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🔍 Filtros")
    st.divider()

    # Tipo de propiedad
    tipos = ["Todos"] + sorted(df["propertyType"].dropna().unique().tolist())
    sel_tipo = st.selectbox("Tipo de propiedad", tipos)

    # Operación
    ops = ["Todos"] + sorted(df["operation"].dropna().unique().tolist())
    sel_op = st.selectbox("Operación", ops)

    # Municipio
    munis = ["Todos"] + sorted(df["municipality"].dropna().unique().tolist())
    sel_muni = st.selectbox("Municipio", munis)

    st.divider()

    # Rango de precio
    min_p, max_p = int(df["price"].min()), int(df["price"].max())
    price_range = st.slider("Precio (€)", min_p, max_p, (min_p, max_p), step=5000,
                            format="%d €")

    # Habitaciones
    max_r = int(df["rooms"].max())
    rooms_range = st.slider("Habitaciones", 0, max_r, (0, max_r))

    st.divider()
    st.caption(f"Dataset: {len(df):,} inmuebles totales")


# ── Aplicar filtros ───────────────────────────────────────────────────────────
filtered = df.copy()
if sel_tipo  != "Todos": filtered = filtered[filtered["propertyType"] == sel_tipo]
if sel_op    != "Todos": filtered = filtered[filtered["operation"]    == sel_op]
if sel_muni  != "Todos": filtered = filtered[filtered["municipality"] == sel_muni]
filtered = filtered[
    (filtered["price"] >= price_range[0]) & (filtered["price"] <= price_range[1]) &
    (filtered["rooms"] >= rooms_range[0]) & (filtered["rooms"] <= rooms_range[1])
]


# ── Título ────────────────────────────────────────────────────────────────────
st.title("🏠 Dashboard Idealista — Mercado Inmobiliario")
st.markdown(f"Mostrando **{len(filtered):,}** inmuebles de **{len(df):,}** totales")
st.divider()


# ── KPIs ──────────────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)

avg_price       = filtered["price"].mean()
avg_size        = filtered["size"].mean()
avg_price_m2    = filtered["priceByArea"].replace(0, np.nan).mean()

k1.metric("Total inmuebles",  f"{len(filtered):,}")
k2.metric("Precio medio",     f"{avg_price:,.0f} €")
k3.metric("Tamaño medio",     f"{avg_size:,.0f} m²")
k4.metric("€/m² medio",       f"{avg_price_m2:,.0f} €" if not np.isnan(avg_price_m2) else "—")

st.divider()


# ── Fila 1: Precio por distrito + Tipo de propiedad ───────────────────────────
col_a, col_b = st.columns(2)

with col_a:
    st.subheader("Precio medio por distrito")
    if "district" in filtered.columns and filtered["district"].notna().any():
        dist_df = (filtered.groupby("district")["price"]
                   .mean().sort_values(ascending=False).head(12).reset_index())
        dist_df.columns = ["Distrito", "Precio medio (€)"]
        fig = px.bar(dist_df, x="Distrito", y="Precio medio (€)",
                     color="Precio medio (€)", color_continuous_scale="Blues",
                     text_auto=".2s")
        fig.update_layout(xaxis_tickangle=-40, coloraxis_showscale=False,
                          margin=dict(t=20, b=60))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sin datos de distrito con los filtros actuales.")

with col_b:
    st.subheader("Distribución por tipo de propiedad")
    tipo_df = filtered["propertyType"].value_counts().reset_index()
    tipo_df.columns = ["Tipo", "Cantidad"]
    fig2 = px.pie(tipo_df, values="Cantidad", names="Tipo",
                  color_discrete_sequence=px.colors.qualitative.Set3,
                  hole=0.35)
    fig2.update_layout(margin=dict(t=20))
    st.plotly_chart(fig2, use_container_width=True)


# ── Fila 2: Scatter + Histograma ──────────────────────────────────────────────
col_c, col_d = st.columns(2)

with col_c:
    st.subheader("Tamaño vs Precio")
    fig3 = px.scatter(
        filtered.sample(min(3000, len(filtered)), random_state=42),
        x="size", y="price", color="propertyType",
        opacity=0.55, size_max=8,
        labels={"size": "Tamaño (m²)", "price": "Precio (€)", "propertyType": "Tipo"},
        hover_data=["municipality", "rooms", "bathrooms"]
    )
    fig3.update_layout(margin=dict(t=20))
    st.plotly_chart(fig3, use_container_width=True)

with col_d:
    st.subheader("Distribución de precios")
    fig4 = px.histogram(filtered, x="price", nbins=60,
                        color_discrete_sequence=["#2196F3"],
                        labels={"price": "Precio (€)", "count": "Frecuencia"})
    fig4.update_layout(margin=dict(t=20))
    st.plotly_chart(fig4, use_container_width=True)


# ── Mapa ──────────────────────────────────────────────────────────────────────
st.subheader("Mapa de inmuebles")

map_df = filtered.dropna(subset=["latitude", "longitude"])
if len(map_df) > 0:
    sample_map = map_df.sample(min(2500, len(map_df)), random_state=42)
    fig_map = px.scatter_mapbox(
        sample_map,
        lat="latitude", lon="longitude",
        color="price", size="size",
        color_continuous_scale="RdYlGn_r",
        size_max=12, zoom=10, height=480,
        mapbox_style="open-street-map",
        hover_data={"price": True, "size": True, "rooms": True,
                    "propertyType": True, "municipality": True,
                    "latitude": False, "longitude": False},
        labels={"price": "Precio (€)", "size": "Tamaño (m²)"}
    )
    fig_map.update_layout(margin=dict(t=10, b=0))
    st.plotly_chart(fig_map, use_container_width=True)
else:
    st.info("Sin coordenadas disponibles con los filtros actuales.")


# ── Fila 3: Precio por habitaciones + Exterior / Ascensor ─────────────────────
col_e, col_f = st.columns(2)

with col_e:
    st.subheader("Precio medio por habitaciones")
    rooms_df = (filtered.groupby("rooms")["price"]
                .mean().reset_index())
    rooms_df.columns = ["Habitaciones", "Precio medio (€)"]
    fig5 = px.bar(rooms_df, x="Habitaciones", y="Precio medio (€)",
                  color="Precio medio (€)", color_continuous_scale="Greens",
                  text_auto=".2s")
    fig5.update_layout(coloraxis_showscale=False, margin=dict(t=20))
    st.plotly_chart(fig5, use_container_width=True)

with col_f:
    st.subheader("Precio medio: Exterior vs Interior / Con vs Sin ascensor")
    ext_df = filtered.groupby("exterior")["price"].mean().reset_index()
    ext_df["exterior"] = ext_df["exterior"].map({True: "Exterior", False: "Interior"})
    ext_df.columns = ["Tipo", "Precio medio (€)"]

    lift_df = filtered.groupby("hasLift")["price"].mean().reset_index()
    lift_df["hasLift"] = lift_df["hasLift"].map({True: "Con ascensor", False: "Sin ascensor"})
    lift_df.columns = ["Tipo", "Precio medio (€)"]

    combined = pd.concat([ext_df, lift_df])
    fig6 = px.bar(combined, x="Tipo", y="Precio medio (€)",
                  color="Tipo", text_auto=".2s",
                  color_discrete_sequence=px.colors.qualitative.Pastel)
    fig6.update_layout(showlegend=False, margin=dict(t=20))
    st.plotly_chart(fig6, use_container_width=True)


# ── Footer ────────────────────────────────────────────────────────────────────
st.divider()
st.caption("PEC4 · Visualización de Datos · Frederic Martin Moragon · Fuente: Idealista")
