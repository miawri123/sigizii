# File: core/clustering_logic.py
# Tujuan: Berisi logika inti K-Means agar bisa dipakai ulang.

import pandas as pd
import sqlite3
import os
import joblib
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, 'sigizi.db')


def run_kmeans_analysis(k=6):
    """
    Menjalankan analisis K-Means dari awal hingga akhir.
    Melatih model, menganalisis cluster, dan mengembalikan hasilnya.
    """
    print("Memulai analisis K-Means...")

    # 1. Muat Data
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM makanan", conn)
    conn.close()

    # 2. Persiapan Data
    features = ['Kalori (kcal/100g)', 'Protein (g/100g)',
                'Karbohidrat (g/100g)', 'Lemak (g/100g)']
    if 'Serat (g/100g)' in df.columns:
        features.append('Serat (g/100g)')

    df_cleaned = df.dropna(subset=features).copy()
    X = df_cleaned[features]

    # 3. Standardisasi
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # 4. Pelatihan Model
    kmeans_model = KMeans(n_clusters=k, random_state=42, n_init=10)
    kmeans_model.fit(X_scaled)

    # 5. Simpan Model (untuk dipakai di recommender.py)
    joblib.dump(kmeans_model, 'kmeans_model.pkl')
    joblib.dump(scaler, 'clustering_scaler.pkl')
    print("Model K-Means dan scaler telah dilatih dan disimpan.")

    # 6. Analisis Hasil untuk Ditampilkan
    df_cleaned['Cluster'] = kmeans_model.labels_

    # Dapatkan nilai rata-rata (centroid) asli
    centroids = scaler.inverse_transform(kmeans_model.cluster_centers_)
    df_centroids = pd.DataFrame(centroids, columns=features).round(2)

    hasil_json = {
        'jumlah_cluster': k,
        'fitur_analisis': features,
        'clusters': []
    }

    for i in range(k):
        cluster_data = df_cleaned[df_cleaned['Cluster'] == i]

        # Ambil 5 contoh makanan
        sample_size = min(5, len(cluster_data))
        contoh_makanan = []
        if sample_size > 0:
            contoh_makanan = cluster_data['Nama Makanan'].sample(sample_size).tolist()

        hasil_json['clusters'].append({
            'cluster_id': i,
            'centroid': df_centroids.iloc[i].to_dict(),
            'jumlah_anggota': len(cluster_data),
            'contoh_makanan': contoh_makanan
        })

    return hasil_json
