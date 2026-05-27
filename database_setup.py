# File: database_setup.py
import sqlite3
import pandas as pd

# Nama file database
DB_FILE = "sigizi.db"
# Nama file CSV Anda
CSV_FILE = "data/makanan_sehat.csv"

# Buat koneksi ke database (akan membuat file jika belum ada)
conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()

# 1. Buat tabel 'makanan' dan pindahkan data dari CSV ke dalamnya
print("Membuat tabel 'makanan'...")
# Hapus tabel jika sudah ada untuk menghindari error
cursor.execute("DROP TABLE IF EXISTS makanan")
# Baca data dari CSV
df_makanan = pd.read_csv(CSV_FILE)
# Simpan DataFrame ke dalam tabel SQL
df_makanan.to_sql("makanan", conn, index=False)
print("Data makanan berhasil dipindahkan dari CSV ke database.")

# 2. Buat tabel 'ratings' untuk menyimpan rating pengguna
print("Membuat tabel 'ratings'...")
cursor.execute("DROP TABLE IF EXISTS ratings")
cursor.execute("""
CREATE TABLE ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    nama_makanan TEXT NOT NULL,
    rating INTEGER NOT NULL, -- 1 untuk 'suka', -1 untuk 'tidak suka'
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")
print("Tabel 'ratings' berhasil dibuat.")

# Tutup koneksi
conn.commit()
conn.close()

print(f"\nDatabase '{DB_FILE}' dan tabel-tabelnya berhasil disiapkan!")