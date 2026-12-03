import hashlib
import hmac
import json
import os
import re
import time

import streamlit as st

FILE_AKUN = "users.json"
MAKS_GAGAL = 5
DURASI_KUNCI = 30  # detik


# ==========================================
# FUNGSI BANTU
# ==========================================
def muat_akun():
    if os.path.exists(FILE_AKUN):
        with open(FILE_AKUN, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def simpan_akun(akun):
    with open(FILE_AKUN, "w", encoding="utf-8") as f:
        json.dump(akun, f, indent=2)


def buat_hash(password, salt=None):
    salt = salt or os.urandom(16)
    hasil = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return {"salt": salt.hex(), "hash": hasil.hex()}


def cek_password(password, data):
    hasil = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(data["salt"]), 200_000
    )
    return hmac.compare_digest(hasil.hex(), data["hash"])


def proses_login(username, password):
    # Cek kunci sementara
    sisa = st.session_state.kunci_sampai - time.time()
    if sisa > 0:
        st.error(f"Terlalu banyak percobaan. Coba lagi dalam {int(sisa)} detik.")
        return

    akun = muat_akun()
    data = akun.get(username)
    if data and cek_password(password, data):
        st.session_state.gagal = 0
        st.session_state.login_berhasil = True
        st.session_state.user_aktif = username
        st.rerun()
    else:
        st.session_state.gagal += 1
        if st.session_state.gagal >= MAKS_GAGAL:
            st.session_state.kunci_sampai = time.time() + DURASI_KUNCI
            st.session_state.gagal = 0
        # Pesan sengaja sama agar tidak membocorkan username yang ada
        st.error("Username atau password salah.")


def proses_daftar(username, password, konfirmasi):
    if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", username):
        st.warning("Username 3-20 karakter: huruf, angka, atau underscore.")
    elif len(password) < 8:
        st.warning("Password minimal 8 karakter.")
    elif password != konfirmasi:
        st.warning("Konfirmasi password tidak sama.")
    else:
        akun = muat_akun()
        if username in akun:
            st.error("Username sudah terdaftar.")
        else:
            akun[username] = buat_hash(password)
            simpan_akun(akun)
            st.success("Akun berhasil dibuat! Silakan masuk di tab Masuk.")


# ==========================================
# STATE
# ==========================================
st.session_state.setdefault("login_berhasil", False)
st.session_state.setdefault("user_aktif", "")
st.session_state.setdefault("gagal", 0)
st.session_state.setdefault("kunci_sampai", 0.0)


# ==========================================
# TAMPILAN
# ==========================================
def halaman_login():
    st.title("♻️ Sistem Pengelolaan Sampah")

    tab_masuk, tab_daftar = st.tabs(["Masuk", "Buat Akun"])

    with tab_masuk:
        with st.form("form_masuk"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            kirim = st.form_submit_button("Masuk", use_container_width=True)
        if kirim:
            proses_login(username.strip(), password)

    with tab_daftar:
        with st.form("form_daftar"):
            u = st.text_input("Username baru")
            p = st.text_input("Password baru", type="password")
            k = st.text_input("Ulangi password", type="password")
            kirim = st.form_submit_button("Daftar", use_container_width=True)
        if kirim:
            proses_daftar(u.strip(), p, k)


def halaman_utama():
    st.title("♻️ Sistem Pengelolaan Sampah")
    st.write(f"Halo, **{st.session_state.user_aktif}**!")

    if st.button("Logout"):
        st.session_state.login_berhasil = False
        st.session_state.user_aktif = ""
        st.rerun()

    # TODO: letakkan menu pemilahan, notifikasi, dan jadwal di sini


if st.session_state.login_berhasil:
    halaman_utama()
else:
    halaman_login()

# ==========================================
# HALAMAN UTAMA (SETELAH LOGIN)
# ==========================================
    st.title("Sistem Pengelolaan Sampah")
    st.write("Pengguna aktif:", st.session_state.user_aktif)

    menu = st.radio(
        "Pilih Bagian",
        [
            "2. Pemilahan Sampah",
            "3. Notifikasi Sampah Penuh",
            "4. Jadwal Pengangkutan Sampah",
        ],
    )

    if st.button("Logout"):
        st.session_state.login_berhasil = False
        st.session_state.user_aktif = ""
        st.rerun()

    st.divider()

    # ------------------------------------------
    # 2. PEMILAHAN SAMPAH
    # ------------------------------------------
    if menu == "2. Pemilahan Sampah":
        st.header("2. Pemilahan Sampah")
        st.write("Pilih jenis sampah yang ingin dipilah.")

        nama = st.text_input("Nama Sampah")
        jenis = st.selectbox(
            "Jenis Sampah",
            ["Organik", "Anorganik", "B3"]
        )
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
                st.session_state.riwayat_sampah.append({
                    "Nama": nama,
                    "Jenis": jenis,
                    "Berat (kg)": berat
                })

                tambahan = int(berat * 5)
                st.session_state.kapasitas[jenis] = min(
                    100, st.session_state.kapasitas[jenis] + tambahan
                )

                st.success("Sampah berhasil dicatat!")

        st.subheader("Riwayat Pemilahan")
        st.table(st.session_state.riwayat_sampah)

    # ------------------------------------------
    # 3. NOTIFIKASI SAMPAH PENUH
    # ------------------------------------------
    elif menu == "3. Notifikasi Sampah Penuh":
        st.header("3. Notifikasi Sampah Penuh")
        batas_penuh = st.slider("Batas Kapasitas Penuh (%)", 50, 100, 80)

        pilih_bak = st.selectbox("Pilih Bak Sampah", ["Organik", "Anorganik", "B3"])
        nilai_bak = st.session_state.kapasitas[pilih_bak]

        st.metric("Kapasitas Bak " + pilih_bak, f"{nilai_bak}%")

        if nilai_bak >= batas_penuh:
            st.error("Sampah penuh! Tempat sampah perlu segera dikosongkan.")
        elif nilai_bak >= 50:
            st.warning("Kapasitas sampah sudah cukup terisi.")
        else:
            st.success("Kapasitas sampah masih aman.")

        if st.button("Kosongkan Bak Terpilih"):
            st.session_state.kapasitas[pilih_bak] = 0
            st.success("Bak sampah berhasil dikosongkan.")
            st.rerun()

        st.subheader("Ringkasan Semua Bak")
        ringkasan = [
            {"Jenis": k, "Kapasitas (%)": v}
            for k, v in st.session_state.kapasitas.items()
        ]
        st.table(ringkasan)

    # ------------------------------------------
    # 4. JADWAL PENGANGKUTAN SAMPAH
    # ------------------------------------------
    elif menu == "4. Jadwal Pengangkutan Sampah":
        st.header("4. Jadwal Pengangkutan Sampah")
        st.write("Pengangkutan dari TPS ke tempat pengolahan atau pemrosesan akhir.")

        hari = st.selectbox("Hari", ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"])
        waktu = st.radio("Waktu", ["Pagi", "Siang", "Sore"])
        jenis_angkut = st.selectbox("Jenis Sampah Diangkut", ["Organik", "Anorganik", "B3"])
        tujuan = st.text_input("Tujuan Pengolahan / Pemrosesan Akhir")
        konfirmasi = st.checkbox("Jadwal sudah sesuai")

        if st.button("Tambah Jadwal"):
            if tujuan == "":
                st.warning("Isi tujuan pengangkutan terlebih dahulu.")
            elif not konfirmasi:
                st.warning("Centang konfirmasi jadwal terlebih dahulu.")
            else:
                st.session_state.jadwal.append({
                    "Hari": hari,
                    "Waktu": waktu,
                    "Jenis": jenis_angkut,
                    "Tujuan": tujuan,
                    "Status": "Terjadwal",
                })
                st.success("Jadwal pengangkutan ditambahkan.")

        st.subheader("Daftar Jadwal Pengangkutan")
        st.table(st.session_state.jadwal)
