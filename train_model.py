# File: train_model.py
# Tujuan: Membaca data rating dari database dan melatih model Collaborative Filtering.

import pandas as pd
import sqlite3
from surprise import Dataset, Reader, SVD
from surprise.dump import dump
import os

print("--- Memulai Proses Pelatihan Model Rekomendasi ---")

# Path ke file database
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'sigizi.db')
MODEL_PATH = os.path.join(BASE_DIR, 'recommendation_model.pkl')

try:
    # 1. Muat data rating dari database
    conn = sqlite3.connect(DB_PATH)
    query = "SELECT user_id, nama_makanan, rating FROM ratings"
    df_ratings = pd.read_sql_query(query, conn)
    conn.close()

    if df_ratings.empty:
        print("Peringatan: Tidak ada data rating di database. Model tidak bisa dilatih.")
        exit()

    print(f"Berhasil memuat {len(df_ratings)} data rating dari database.")

    # 2. Siapkan data untuk library Surprise
    # Kita perlu mendefinisikan skala rating kita, yaitu dari -1 (tidak suka) hingga 1 (suka)
    reader = Reader(rating_scale=(-1, 1))
    data = Dataset.load_from_df(df_ratings[['user_id', 'nama_makanan', 'rating']], reader)

    # 3. Pilih dan konfigurasikan algoritma Machine Learning
    # SVD (Singular Value Decomposition) adalah algoritma Collaborative Filtering yang kuat dan populer.
    algo = SVD()

    # 4. Latih model menggunakan seluruh data yang ada
    print("Memulai pelatihan model SVD...")
    trainset = data.build_full_trainset()
    algo.fit(trainset)
    print("Pelatihan model berhasil diselesaikan.")

    # 5. Simpan model yang sudah dilatih ke dalam sebuah file
    # File ini akan menjadi "otak" AI yang bisa kita panggil kapan saja.
    print(f"Menyimpan model ke file: {MODEL_PATH}")
    dump(MODEL_PATH, algo=algo)

    print("\n--- Proses Selesai! ---")
    print("Model rekomendasi Anda telah berhasil dilatih dan disimpan.")

except Exception as e:
    print(f"\n--- Terjadi Error ---")
    print(f"Error: {e}")