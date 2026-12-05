import pandas as pd
import streamlit as st

from database import init_db, authenticate_user, add_user


def main():
    # ---------- Konfigurasi halaman (cukup sekali) ----------
    st.set_page_config(
        page_title="Aplikasi Pengelolaan Sampah",
        page_icon="♻️",
        layout="centered",
    )

    # ---------- Inisialisasi database ----------
    init_db()

    # ---------- Inisialisasi session_state (sekali di awal) ----------
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if "username" not in st.session_state:
        st.session_state.username = ""
    if "riwayat_sampah" not in st.session_state:
        st.session_state.riwayat_sampah = []
    if "kapasitas" not in st.session_state:
        st.session_state.kapasitas = {"Organik": 0, "Anorganik": 0, "B3": 0}
    if "jadwal" not in st.session_state:
        st.session_state.jadwal = [
            {"Hari": "Senin", "Jam": "07:00", "Jenis": "Organik", "Blok": "Blok A", "Petugas": "Budi"},
            {"Hari": "Selasa", "Jam": "07:00", "Jenis": "Anorganik", "Blok": "Blok B", "Petugas": "Andi"},
            {"Hari": "Kamis", "Jam": "08:00", "Jenis": "B3", "Blok": "Semua Blok", "Petugas": "Siti"},
        ]

    # ---------- Menu di sidebar ----------
    menu = st.sidebar.radio(
        "Fitur Pada Aplikasi Kami",
        ["Login", "Pemilahan Sampah", "Notifikasi Sampah Penuh", "Jadwal Pengangkutan Sampah"],
    )

    # ---------- 1. Login ----------
    if menu == "Login":
        st.title("♻️ Sistem Pengelolaan Sampah")
        st.caption("Silakan login atau buat akun baru.")

        tab_login, tab_register = st.tabs(["🔐 Login", "📝 Buat Akun Baru"])

        # ----- Tab Login -----
        with tab_login:
            st.subheader("Login Pengguna")

            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                tombol_login = st.form_submit_button(
                    "Login", type="primary", use_container_width=True
                )

            if tombol_login:
                user = authenticate_user(username.strip(), password)
                if user:
                    st.session_state.logged_in = True
                    st.session_state.username = user["username"]
                    st.success("Login berhasil!")
                else:
                    st.error("Username atau password salah.")

        # ----- Tab Buat Akun Baru -----
        with tab_register:
            st.subheader("Registrasi Akun Baru")

            with st.form("register_form", clear_on_submit=True):
                new_username = st.text_input("Buat Username")
                new_password = st.text_input("Buat Password", type="password")
                confirm_password = st.text_input("Konfirmasi Password", type="password")
                tombol_daftar = st.form_submit_button(
                    "Buat Akun Baru", type="primary", use_container_width=True
                )

            if tombol_daftar:
                if not new_username.strip():
                    st.error("Username wajib diisi.")
                elif len(new_username.strip()) < 3:
                    st.error("Username minimal 3 karakter.")
                elif len(new_password) < 6:
                    st.error("Password minimal 6 karakter.")
                elif new_password != confirm_password:
                    st.error("Konfirmasi password tidak cocok.")
                else:
                    berhasil = add_user(new_username.strip(), new_password, "petugas")
                    if berhasil:
                        st.success("Akun berhasil dibuat! Silakan login.")
                    else:
                        st.error("Username sudah digunakan.")

        # ----- Informasi Login -----
        if st.session_state.logged_in:
            st.divider()
            st.success(f"Selamat datang, {st.session_state.username}!")

            if st.button("Logout"):
                st.session_state.logged_in = False
                st.session_state.username = ""
                st.rerun()

    # ---------- 2. Pemilahan Sampah ----------
    elif menu == "Pemilahan Sampah":
        st.title("🚮 Pemilahan Sampah")
        st.write("Pilih jenis sampah yang ingin dipilah.")

        nama = st.text_input("Nama Sampah")
        jenis = st.selectbox("Jenis Sampah", ["Organik", "Anorganik", "B3"])
        berat = st.number_input("Berat (kg)", 0.1, 50.0, 1.0)

        if jenis == "Organik":
            st.success("🌱 Organik: sisa makanan, daun, kulit buah.")
        elif jenis == "Anorganik":
            st.info("♻️ Anorganik: plastik, kertas, kaleng.")
        else:
            st.warning("⚠️ B3: baterai, lampu, obat kedaluwarsa.")

        if st.button("Catat Sampah"):
            if nama.strip() == "":
                st.error("Nama sampah harus diisi!")
            else:
                st.session_state.riwayat_sampah.append(
                    {"Nama": nama, "Jenis": jenis, "Berat (kg)": berat}
                )
                tambahan = int(berat * 5)
                st.session_state.kapasitas[jenis] = min(
                    100, st.session_state.kapasitas[jenis] + tambahan
                )
                st.success("Sampah berhasil dicatat!")

        st.subheader("Kapasitas Tempat Sampah")
        for j, persen in st.session_state.kapasitas.items():
            st.write(f"{j}: {persen}%")
            st.progress(persen / 100)

        st.subheader("Riwayat Pemilahan")
        if st.session_state.riwayat_sampah:
            st.table(st.session_state.riwayat_sampah)
        else:
            st.info("Belum ada riwayat.")

    # ---------- 3. Notifikasi Sampah Penuh ----------
    elif menu == "Notifikasi Sampah Penuh":
        st.title("🗑️ Notifikasi Sampah Penuh")
        batas = st.slider("Batas penuh (%)", 50, 100, 80)
        data = pd.DataFrame({
            "Lokasi": ["Blok A", "Blok B"],
            "Isi (%)": [92, 45],
        })
        data = st.data_editor(data, hide_index=True, use_container_width=True)
        penuh = data[data["Isi (%)"] >= batas]

        c1, c2 = st.columns(2)
        c1.metric("Total Tempat Sampah", len(data))
        c2.metric("Sudah Penuh", len(penuh))

        for _, r in penuh.iterrows():
            st.error(f"🚨 {r['Lokasi']} penuh ({r['Isi (%)']}%)")
        st.bar_chart(data.set_index("Lokasi"))

    # ---------- 4. Jadwal Pengangkutan Sampah ----------
    elif menu == "Jadwal Pengangkutan Sampah":
        st.title("🚛 Jadwal Pengangkutan Sampah")

        col1, col2, col3, col4, col5 = st.columns(5)
        hari = col1.selectbox("Hari", ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"])
        jam = col2.text_input("Jam", "07:00")
        jenis = col3.selectbox("Jenis", ["Organik", "Anorganik", "B3"])
        blok = col4.text_input("Blok", "Blok A")
        petugas = col5.text_input("Petugas", "Budi")

        if st.button("Tambah Jadwal"):
            st.session_state.jadwal.append(
                {"Hari": hari, "Jam": jam, "Jenis": jenis, "Blok": blok, "Petugas": petugas}
            )

        st.divider()

        pilih_jenis = st.radio(
            "Pilih Jenis Sampah:", ["Semua", "Organik", "Anorganik", "B3"], horizontal=True
        )
        df = pd.DataFrame(st.session_state.jadwal)
        if pilih_jenis != "Semua":
            df = df[df["Jenis"] == pilih_jenis]
        st.dataframe(df, use_container_width=True, hide_index=True)


main()
