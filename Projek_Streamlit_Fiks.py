import pandas as pd
import streamlit as st

st.set_page_config(page_title="Notifikasi Sampah Penuh", page_icon="🗑️")
st.title("🗑️ Notifikasi Sampah Penuh")

# Batas peringatan (di halaman utama)
batas = st.slider("Batas penuh (%)", 50, 100, 80)

# Data tempat sampah (ubah level isi langsung di tabel)
data = pd.DataFrame({
    "Lokasi": ["Kantin", "Lapangan", "Kelas XI-A", "Perpustakaan", "Gerbang"],
    "Isi (%)": [92, 45, 78, 30, 85],
})
data = st.data_editor(data, hide_index=True, use_container_width=True)

penuh = data[data["Isi (%)"] >= batas]

# Metric
c1, c2 = st.columns(2)
c1.metric("Total Tempat Sampah", len(data))
c2.metric("Sudah Penuh", len(penuh))

# Notifikasi
if penuh.empty:
    st.success("✅ Semua tempat sampah masih aman.")
else:
    for _, r in penuh.iterrows():
        st.error(f"🚨 {r['Lokasi']} penuh ({r['Isi (%)']}%) - segera kosongkan!")
        st.toast(f"{r['Lokasi']} penuh!", icon="🚨")

# Grafik level isi
st.bar_chart(data.set_index("Lokasi"))