from datetime import datetime
import pandas as pd
import streamlit as st

st.sidebar.title("Sistem Pengelolaan Sampah")
halaman = st.sidebar.selectbox("Login","Pemilahan sampah","Notifikasi Sampah Penuh","Jadwal Pengangkutan Sampah")


if halaman == "Notifikasi Sampah Penuh":

 def _init_data_sampah():
  """Inisialisasi data awal tempat sampah di session_state."""
  if "data_sampah" not in st.session_state:
    st.session_state.data_sampah = pd.DataFrame([
        {
            "ID": "TS-01",
            "Lokasi": "Taman Kota - Gerbang Utara",
            "Jenis": "Anorganik",
            "Kapasitas (%)": 92,
            "Terakhir Update": "14:50 WIB",
            "Status Pengangkutan": "Menunggu",
        },
        {
            "ID": "TS-02",
            "Lokasi": "Pasar Blok A - Area Kantin",
            "Jenis": "Organik",
            "Kapasitas (%)": 85,
            "Terakhir Update": "15:02 WIB",
            "Status Pengangkutan": "Menunggu",
        },
        {
            "ID": "TS-03",
            "Lokasi": "Jl. Merdeka No. 12",
            "Jenis": "Campuran",
            "Kapasitas (%)": 64,
            "Terakhir Update": "14:30 WIB",
            "Status Pengangkutan": "Normal",
        },
        {
            "ID": "TS-04",
            "Lokasi": "Halte Sekolah Negeri 2",
            "Jenis": "Anorganik",
            "Kapasitas (%)": 35,
            "Terakhir Update": "14:15 WIB",
            "Status Pengangkutan": "Normal",
        },
    ])


def notifikasi_sampah_penuh():
  _init_data_sampah()

  st.title("🚨 Notifikasi Sampah Penuh")
  st.caption(
      "Pantau kapasitas tempat sampah dan tindak lanjuti peringatan saat"
      " mencapai batas."
  )

  # --- PENGATURAN AMBANG BATAS & FILTER ---
  col_set1, col_set2, col_set3 = st.columns([1.2, 1.2, 1.6])
  with col_set1:
    batas_penuh = st.slider(
        "Batas Notifikasi Penuh (%)",
        min_value=50,
        max_value=100,
        value=80,
        step=5,
    )
  with col_set2:
    filter_status = st.selectbox(
        "Filter Status",
        ["Semua", "Penuh (Perlu Diangkut)", "Hampir Penuh", "Aman"],
    )
  with col_set3:
    cari_lokasi = st.text_input(
        "Cari Lokasi / ID", placeholder="Contoh: TS-01 atau Taman"
    )

  df = st.session_state.data_sampah.copy()

  # Tentukan status berdasarkan kapasitas & batas_penuh
  def tentukan_status(kap):
    if kap >= batas_penuh:
      return "Penuh (Perlu Diangkut)"
    elif kap >= batas_penuh - 15:
      return "Hampir Penuh"
    return "Aman"

  df["Status Kapasitas"] = df["Kapasitas (%)"].apply(tentukan_status)

  # --- RINGKASAN METRIK ---
  total_unit = len(df)
  jumlah_penuh = int((df["Status Kapasitas"] == "Penuh (Perlu Diangkut)").sum())
  jumlah_hampir = int((df["Status Kapasitas"] == "Hampir Penuh").sum())

  m1, m2, m3 = st.columns(3)
  m1.metric("Total Tempat Sampah", f"{total_unit} Titik")
  m2.metric("Notifikasi Penuh", f"{jumlah_penuh} Titik", delta_color="inverse")
  m3.metric("Hampir Penuh", f"{jumlah_hampir} Titik")

  st.divider()

  # --- DAFTAR NOTIFIKASI AKTIF ---
  st.subheader("📢 Daftar Notifikasi")
  df_penuh = df[df["Status Kapasitas"] == "Penuh (Perlu Diangkut)"]

  if df_penuh.empty:
    st.success(
        f"Tidak ada tempat sampah yang mencapai batas penuh ({batas_penuh}%)."
    )
  else:
    for _, row in df_penuh.iterrows():
      st.error(
          f"[{row['ID']}] {row['Lokasi']} — Kapasitas {row['Kapasitas (%)']}% "
          f"({row['Jenis']}) • Update: {row['Terakhir Update']} • Status: *{row['Status Pengangkutan']}*"
      )

  # --- SIMULASI / UPDATE KAPASITAS CEPAT ---
  with st.expander("🛠️ Simulasi / Update Kapasitas Tempat Sampah"):
    pilihan_id = st.selectbox("Pilih Tempat Sampah", df["ID"].tolist())
    kap_lama = int(df.loc[df["ID"] == pilihan_id, "Kapasitas (%)"].iloc[0])
    kap_baru = st.slider(
        "Kapasitas Baru (%)", 0, 100, value=kap_lama, key="slider_kap_baru"
    )

    c_btn1, c_btn2 = st.columns(2)
    with c_btn1:
      if st.button("Simpan Kapasitas", type="primary"):
        idx = st.session_state.data_sampah.index[
            st.session_state.data_sampah["ID"] == pilihan_id
        ]
        st.session_state.data_sampah.loc[idx, "Kapasitas (%)"] = kap_baru
        st.session_state.data_sampah.loc[idx, "Terakhir Update"] = (
            datetime.now().strftime("%H:%M WIB")
        )
        st.session_state.data_sampah.loc[idx, "Status Pengangkutan"] = (
            "Menunggu" if kap_baru >= batas_penuh else "Normal"
        )
        st.rerun()

    with c_btn2:
      if st.button("Tandai Sudah Diangkut (Reset 0%)"):
        idx = st.session_state.data_sampah.index[
            st.session_state.data_sampah["ID"] == pilihan_id
        ]
        st.session_state.data_sampah.loc[idx, "Kapasitas (%)"] = 0
        st.session_state.data_sampah.loc[idx, "Terakhir Update"] = (
            datetime.now().strftime("%H:%M WIB")
        )
        st.session_state.data_sampah.loc[idx, "Status Pengangkutan"] = (
            "Sudah Diangkut"
        )
        st.rerun()

  # --- TABEL MONITORING ---
  st.subheader("📊 Tabel Monitoring")
  df_tampil = df.copy()
  if filter_status != "Semua":
    df_tampil = df_tampil[df_tampil["Status Kapasitas"] == filter_status]
  if cari_lokasi.strip():
    q = cari_lokasi.strip().lower()
    df_tampil = df_tampil[
        df_tampil["ID"].str.lower().str.contains(q)
        | df_tampil["Lokasi"].str.lower().str.contains(q)
    ]

  st.dataframe(
      df_tampil[[
          "ID",
          "Lokasi",
          "Jenis",
          "Kapasitas (%)",
          "Status Kapasitas",
          "Status Pengangkutan",
          "Terakhir Update",
      ]],
      use_container_width=True,
      hide_index=True,
  )


# Memungkinkan file dijalankan langsung untuk pengujian: streamlit run notifikasi_sampah.py
if __name__ == "__main__":
  st.set_page_config(page_title="Notifikasi Sampah Penuh", page_icon="🚨")
  notifikasi_sampah_penuh()
