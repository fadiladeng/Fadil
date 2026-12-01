
import streamlit as st
import sqlite3
import hashlib
import secrets

# ==========================================
# 1. KONFIGURASI DATABASE
# ==========================================

DB_NAME = "database_sampah.db"


def koneksi():
    return sqlite3.connect(DB_NAME)


def buat_hash(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        100000
    ).hex()


def inisialisasi_database():
    conn = koneksi()
    cursor = conn.cursor()

    # Tabel akun
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL
        )
    """)

    # Tabel riwayat sampah
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sampah (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            jenis TEXT NOT NULL,
            berat REAL NOT NULL
        )
    """)

    # Tabel kapasitas bak
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kapasitas (
            jenis TEXT PRIMARY KEY,
            nilai INTEGER NOT NULL
        )
    """)

    # Tabel jadwal pengangkutan
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jadwal (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hari TEXT NOT NULL,
            waktu TEXT NOT NULL,
            jenis TEXT NOT NULL,
            tujuan TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)

    # Akun admin bawaan
    salt = secrets.token_hex(16)
    password_hash = buat_hash("1234", salt)

    cursor.execute("""
        INSERT OR IGNORE INTO users
        (username, password_hash, salt)
        VALUES (?, ?, ?)
    """, ("admin", password_hash, salt))

    # Data kapasitas awal
    for jenis, nilai in [
        ("Organik", 55),
        ("Anorganik", 85),
        ("B3", 30)
    ]:
        cursor.execute("""
            INSERT OR IGNORE INTO kapasitas
            (jenis, nilai) VALUES (?, ?)
        """, (jenis, nilai))

    # Data sampah awal
    cursor.execute("SELECT COUNT(*) FROM sampah")
    if cursor.fetchone()[0] == 0:
        data_awal = [
            ("Sisa Sayur", "Organik", 2.0),
            ("Botol Plastik", "Anorganik", 1.0),
            ("Baterai Bekas", "B3", 0.5)
        ]
        cursor.executemany("""
            INSERT INTO sampah (nama, jenis, berat)
            VALUES (?, ?, ?)
        """, data_awal)

    # Jadwal awal
    cursor.execute("SELECT COUNT(*) FROM jadwal")
    if cursor.fetchone()[0] == 0:
        jadwal_awal = [
            ("Senin", "Pagi", "Organik",
             "TPS -> Komposting", "Terjadwal"),
            ("Rabu", "Pagi", "Anorganik",
             "TPS -> Bank Sampah", "Terjadwal"),
            ("Sabtu", "Siang", "B3",
             "TPS -> Pengolahan B3", "Menunggu")
        ]

        cursor.executemany("""
            INSERT INTO jadwal
            (hari, waktu, jenis, tujuan, status)
            VALUES (?, ?, ?, ?, ?)
        """, jadwal_awal)

    conn.commit()
    conn.close()


# ==========================================
# 2. FUNGSI DATABASE
# ==========================================

def login_user(username, password):
    conn = koneksi()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT password_hash, salt
        FROM users WHERE username = ?
    """, (username,))

    data = cursor.fetchone()
    conn.close()

    if data is None:
        return False

    password_hash, salt = data
    return secrets.compare_digest(
        buat_hash(password, salt),
        password_hash
    )


def tambah_user(username, password):
    conn = koneksi()
    cursor = conn.cursor()

    salt = secrets.token_hex(16)
    password_hash = buat_hash(password, salt)

    try:
        cursor.execute("""
            INSERT INTO users (username, password_hash, salt)
            VALUES (?, ?, ?)
        """, (username, password_hash, salt))

        conn.commit()
        berhasil = True

    except sqlite3.IntegrityError:
        berhasil = False

    conn.close()
    return berhasil


def ambil_sampah():
    conn = koneksi()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT nama, jenis, berat
        FROM sampah ORDER BY id DESC
    """)

    data = [
        {"Nama": r[0], "Jenis": r[1], "Berat (kg)": r[2]}
        for r in cursor.fetchall()
    ]

    conn.close()
    return data


def tambah_sampah(nama, jenis, berat):
    conn = koneksi()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO sampah (nama, jenis, berat)
        VALUES (?, ?, ?)
    """, (nama, jenis, berat))

    tambahan = int(berat * 5)

    cursor.execute("""
        UPDATE kapasitas
        SET nilai = MIN(100, nilai + ?)
        WHERE jenis = ?
    """, (tambahan, jenis))

    conn.commit()
    conn.close()


def ambil_kapasitas():
    conn = koneksi()
    cursor = conn.cursor()

    cursor.execute("SELECT jenis, nilai FROM kapasitas")
    data = dict(cursor.fetchall())

    conn.close()
    return data


def kosongkan_bak(jenis):
    conn = koneksi()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE kapasitas SET nilai = 0
        WHERE jenis = ?
    """, (jenis,))

    conn.commit()
    conn.close()


def ambil_jadwal():
    conn = koneksi()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT hari, waktu, jenis, tujuan, status
        FROM jadwal ORDER BY id DESC
    """)

    data = [
        {
            "Hari": r[0],
            "Waktu": r[1],
            "Jenis": r[2],
            "Tujuan": r[3],
            "Status": r[4]
        }
        for r in cursor.fetchall()
    ]

    conn.close()
    return data


def tambah_jadwal(hari, waktu, jenis, tujuan):
    conn = koneksi()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO jadwal
        (hari, waktu, jenis, tujuan, status)
        VALUES (?, ?, ?, ?, ?)
    """, (hari, waktu, jenis, tujuan, "Terjadwal"))

    conn.commit()
    conn.close()


# Buat database saat aplikasi dijalankan
inisialisasi_database()


# ==========================================
# 3. SESSION STATE
# ==========================================

if "login_berhasil" not in st.session_state:
    st.session_state.login_berhasil = False

if "user_aktif" not in st.session_state:
    st.session_state.user_aktif = ""


# ==========================================
# 4. HALAMAN LOGIN DAN REGISTRASI
# ==========================================

if not st.session_state.login_berhasil:

    st.title("Sistem Pengelolaan Sampah")
    st.subheader("1. Login")

    mode_akun = st.radio(
        "Pilihan Akun",
        ["Masuk", "Buat Akun Baru"]
    )

    username = st.text_input("Username")
    password = st.text_input(
        "Password", type="password"
    )

    if mode_akun == "Masuk":

        if st.button("Login"):
            if login_user(username, password):
                st.session_state.login_berhasil = True
                st.session_state.user_aktif = username

                st.success("Login berhasil!")
                st.rerun()
            else:
                st.error("Username atau password salah.")

    else:

        if st.button("Simpan Akun"):
            if not username.strip() or not password:
                st.warning("Username dan password wajib diisi.")

            elif len(password) < 4:
                st.warning("Password minimal 4 karakter.")

            elif tambah_user(username.strip(), password):
                st.success(
                    "Akun berhasil dibuat! Silakan login."
                )

            else:
                st.error("Username sudah terdaftar.")

    st.markdown("**Contoh akun bawaan:**")
    st.code("Username: admin\nPassword: 1234")


# ==========================================
# 5. HALAMAN UTAMA
# ==========================================

else:

    st.title("Sistem Pengelolaan Sampah")

    st.write(
        "Pengguna aktif:",
        st.session_state.user_aktif
    )

    menu = st.radio(
        "Pilih Bagian",
        [
            "2. Pemilahan Sampah",
            "3. Notifikasi Sampah Penuh",
            "4. Jadwal Pengangkutan Sampah"
        ]
    )

    if st.button("Logout"):
        st.session_state.login_berhasil = False
        st.session_state.user_aktif = ""
        st.rerun()

    st.divider()


    # ======================================
    # 6. PEMILAHAN SAMPAH
    # ======================================

    if menu == "2. Pemilahan Sampah":

        st.header("2. Pemilahan Sampah")

        st.write(
            "Pisahkan sampah menjadi Organik, "
            "Anorganik, atau B3."
        )

        nama_sampah = st.text_input("Nama Sampah")

        jenis_sampah = st.selectbox(
            "Jenis Sampah",
            ["Organik", "Anorganik", "B3"]
        )

        berat_sampah = st.number_input(
            "Berat Sampah (kg)",
            min_value=0.1,
            max_value=50.0,
            value=1.0
        )

        if st.button("Catat Sampah"):

            if not nama_sampah.strip():
                st.warning("Masukkan nama sampah.")

            else:
                tambah_sampah(
                    nama_sampah.strip(),
                    jenis_sampah,
                    berat_sampah
                )

                st.success("Data berhasil disimpan ke SQLite!")
                st.rerun()

        st.subheader("Riwayat Pemilahan")

        st.dataframe(
            ambil_sampah(),
            use_container_width=True
        )


    # ======================================
    # 7. NOTIFIKASI SAMPAH PENUH
    # ======================================

    elif menu == "3. Notifikasi Sampah Penuh":

        st.header("3. Notifikasi Sampah Penuh")

        batas_penuh = st.slider(
            "Batas Kapasitas Penuh (%)",
            50, 100, 80
        )

        pilih_bak = st.selectbox(
            "Pilih Bak Sampah",
            ["Organik", "Anorganik", "B3"]
        )

        kapasitas = ambil_kapasitas()
        nilai_bak = kapasitas[pilih_bak]

        st.metric(
            "Kapasitas Bak " + pilih_bak,
            f"{nilai_bak}%"
        )

        st.progress(nilai_bak / 100)

        if nilai_bak >= batas_penuh:
            st.error(
                "Sampah penuh! Bak perlu segera dikosongkan."
            )

        elif nilai_bak >= 50:
            st.warning(
                "Kapasitas sampah sudah cukup terisi."
            )

        else:
            st.success(
                "Kapasitas sampah masih aman."
            )

        if st.button("Kosongkan Bak Terpilih"):
            kosongkan_bak(pilih_bak)
            st.success("Bak berhasil dikosongkan!")
            st.rerun()

        st.subheader("Ringkasan Semua Bak")

        data_kapasitas = [
            {
                "Jenis": jenis,
                "Kapasitas (%)": nilai
            }
            for jenis, nilai in kapasitas.items()
        ]

        st.table(data_kapasitas)


    # ======================================
    # 8. JADWAL PENGANGKUTAN SAMPAH
    # ======================================

    elif menu == "4. Jadwal Pengangkutan Sampah":

        st.header("4. Jadwal Pengangkutan Sampah")

        st.write(
            "Pengangkutan dari TPS ke tempat pengolahan."
        )

        hari = st.selectbox(
            "Hari",
            [
                "Senin", "Selasa", "Rabu",
                "Kamis", "Jumat", "Sabtu", "Minggu"
            ]
        )

        waktu = st.radio(
            "Waktu",
            ["Pagi", "Siang", "Sore"]
        )

        jenis_angkut = st.selectbox(
            "Jenis Sampah Diangkut",
            ["Organik", "Anorganik", "B3"]
        )

        tujuan = st.text_input(
            "Tujuan Pengolahan / Pemrosesan Akhir"
        )

        konfirmasi = st.checkbox(
            "Jadwal sudah sesuai"
        )

        if st.button("Tambah Jadwal"):

            if not tujuan.strip():
                st.warning("Isi tujuan pengangkutan.")

            elif not konfirmasi:
                st.warning("Konfirmasi jadwal terlebih dahulu.")

            else:
                tambah_jadwal(
                    hari,
                    waktu,
                    jenis_angkut,
                    tujuan.strip()
                )

                st.success(
                    "Jadwal berhasil disimpan ke SQLite!"
                )

                st.rerun()

        st.subheader("Daftar Jadwal Pengangkutan")

        st.dataframe(
            ambil_jadwal(),
            use_container_width=True
        )

    st.divider()
    st.caption(
        "Sistem Pengelolaan Sampah | Database SQLite"
    )
