import streamlit as st
import pandas as pd

st.title("🚛 Jadwal Pengangkutan Sampah")

# Simpan data awal di memori
if "data" not in st.session_state:
    st.session_state.data = [
        {"Hari": "Senin", "Jam": "07:00", "Jenis": "Organik", "Blok": "Blok A", "Petugas": "Budi"},
        {"Hari": "Selasa", "Jam": "07:00", "Jenis": "Anorganik", "Blok": "Blok B", "Petugas": "Andi"},
        {"Hari": "Kamis", "Jam": "08:00", "Jenis": "B3", "Blok": "Semua Blok", "Petugas": "Siti"},
    ]

# 5 Input dipisah sejajar ke samping
col1, col2, col3, col4, col5 = st.columns(5)
hari = col1.selectbox("Hari", ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"])
jam = col2.text_input("Jam", "07:00")
jenis = col3.selectbox("Jenis", ["Organik", "Anorganik", "B3"])
blok = col4.text_input("Blok", "Blok A")
petugas = col5.text_input("Petugas", "Budi")

if st.button("Tambah Jadwal"):
    st.session_state.data.append({
        "Hari": hari, "Jam": jam, "Jenis": jenis, "Blok": blok, "Petugas": petugas
    })

st.divider()

# Pilih Jenis Sampah untuk menyaring tabel
pilih_jenis = st.radio("Pilih Jenis Sampah:", ["Semua", "Organik", "Anorganik", "B3"], horizontal=True)

df = pd.DataFrame(st.session_state.data)
if pilih_jenis != "Semua":
    df = df[df["Jenis"] == pilih_jenis]

# Tampilkan tabel
st.dataframe(df, use_container_width=True, hide_index=True)
