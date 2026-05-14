import streamlit as st
import geopandas as gpd
import leafmap.foliumap as leafmap
import tempfile
import numpy as np
import os

st.set_page_config(layout="wide")

st.title("🌿 Smart Irrigation Engineering Designer (MVP)")

st.write("Upload farm boundary (KML or Shapefile ZIP)")

# INPUT
uploaded_file = st.file_uploader("Upload Boundary", type=["kml", "zip"])

crop = st.selectbox(
    "Select Crop",
    ["Wheat", "Maize", "Sugarcane", "Vegetables"]
)

irrigation_type = st.selectbox(
    "Irrigation Type",
    ["Drip", "Sprinkler", "Furrow"]
)

kc_values = {
    "Wheat": 1.15,
    "Maize": 1.2,
    "Sugarcane": 1.25,
    "Vegetables": 1.0
}

eto = 5.0

# PROCESS
if uploaded_file is not None:

    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp.write(uploaded_file.read())
        path = tmp.name

    try:
        if uploaded_file.name.endswith(".kml"):
            gdf = gpd.read_file(path, driver="KML")
        else:
            gdf = gpd.read_file(f"zip://{path}")

        st.success("✅ Farm boundary loaded successfully")

        gdf_proj = gdf.to_crs(epsg=32643)
        area_m2 = gdf_proj.geometry.area.sum()
        area_acres = area_m2 * 0.000247105

        st.subheader("📏 Farm Area")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Area (m²)", f"{area_m2:,.0f}")
        with col2:
            st.metric("Area (Acres)", f"{area_acres:,.2f}")

        kc = kc_values[crop]
        etc = eto * kc

        water_m3_day = (etc / 1000) * area_m2

        st.subheader("💧 Water Requirement")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.write(f"**ET0:** {eto} mm/day")
        with col2:
            st.write(f"**Kc:** {kc}")
        with col3:
            st.write(f"**ETc:** {etc:.2f} mm/day")

        st.metric("Daily Water Demand", f"{water_m3_day:,.0f} m³/day")

        peak_factor = 1.3
        flow_m3_hr = (water_m3_day * peak_factor) / 10

        pressure_head = 20

        pump_hp = (flow_m3_hr * pressure_head) / 75

        tank_days = 2
        tank_volume = water_m3_day * tank_days

        st.subheader("⚙️ Hydraulic Design")
        col1, col2 = st.columns(2)
        
        with col1:
            st.metric("Peak Flow Rate", f"{flow_m3_hr:.2f} m³/hr")
            st.metric("Pump Power", f"{pump_hp:.2f} HP")
        
        with col2:
            st.metric("Pump Head", f"{pressure_head} m")
            st.metric("Tank Size (2-day)", f"{tank_volume:,.0f} m³")

        st.subheader("🚰 Irrigation Equipment")

        if irrigation_type == "Drip":
            emitter_flow = 2
            emitters = int((water_m3_day * 1000) / emitter_flow)
            st.metric("Total Emitters", f"{emitters:,}")

        elif irrigation_type == "Sprinkler":
            sprinkler_flow = 1.5
            sprinklers = int(flow_m3_hr / sprinkler_flow)
            st.metric("Total Sprinklers", f"{sprinklers:,}")

        else:
            st.info("Furrow irrigation - gravity-based system assumed")

        st.subheader("🗺️ Farm Map")
        m = leafmap.Map(center=[34.0, 71.5], zoom=12)
        m.add_gdf(gdf, layer_name="Farm Boundary")
        m.to_streamlit(height=600)

        st.subheader("📊 Design Summary")

        summary_data = {
            "Crop": crop,
            "Irrigation Type": irrigation_type,
            "Area (acres)": round(area_acres, 2),
            "Daily Water (m³)": round(water_m3_day, 2),
            "Peak Flow (m³/hr)": round(flow_m3_hr, 2),
            "Pump Power (HP)": round(pump_hp, 2),
            "Tank Volume (m³)": round(tank_volume, 2)
        }

        st.json(summary_data)

    except Exception as e:
        st.error(f"❌ Error processing file: {e}")
        st.info("Please ensure your file is in valid KML or Shapefile format")

else:
    st.info("👈 Please upload a farm boundary file to get started")