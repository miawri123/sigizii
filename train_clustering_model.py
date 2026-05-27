import pandas as pd
import sqlite3
import os
import joblib
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

print("--- Memulai Pelatihan Model Clustering (K-Means) ---")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'sigizi.db')

try:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM makanan", conn)
    conn.close()
    print(f"Berhasil memuat {len(df)} data makanan.")

    # Fitur untuk clustering (termasuk Serat jika ada)
    features = ['Kalori (kcal/100g)', 'Protein (g/100g)', 'Karbohidrat (g/100g)', 'Lemak (g/100g)']
    if 'Serat (g/100g)' in df.columns:
        features.append('Serat (g/100g)')
    
    df_cleaned = df.dropna(subset=features).copy()
    X = df_cleaned[features]

    # Standardisasi Fitur (SANGAT PENTING untuk K-Means)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    print("Data nutrisi telah distandardisasi.")

    # Pelatihan Model K-Means (kita gunakan 6 cluster untuk variasi yang baik)
    k = 6
    kmeans_model = KMeans(n_clusters=k, random_state=42, n_init=10)
    kmeans_model.fit(X_scaled)
    print(f"Model K-Means (k={k}) berhasil dilatih.")

    # Simpan model dan scaler
    joblib.dump(kmeans_model, 'kmeans_model.pkl')
    joblib.dump(scaler, 'clustering_scaler.pkl')
    print("Model 'kmeans_model.pkl' dan 'clustering_scaler.pkl' telah disimpan.")

    # Analisis Hasil (Untuk Anda beri nama manual di app.py)
    print("\n--- Analisis Hasil Cluster (Centroids) ---")
    df_cleaned['Cluster'] = kmeans_model.labels_
    
    # Menampilkan rata-rata nutrisi (setelah dinormalisasi ulang)
    centroids = scaler.inverse_transform(kmeans_model.cluster_centers_)
    df_centroids = pd.DataFrame(centroids, columns=features)
    print(df_centroids.round(2))
    
    print("\nContoh makanan per cluster:")
    for i in range(k):
        print(f"\n--- CLUSTER {i} ---")
        # Ambil hingga 5 sampel, jika kurang ambil seadanya
        sample_size = min(5, len(df_cleaned[df_cleaned['Cluster'] == i]))
        if sample_size > 0:
            print(df_cleaned[df_cleaned['Cluster'] == i]['Nama Makanan'].sample(sample_size).to_string(index=False))

    print("\n--- Pelatihan Selesai! ---")
    print("Salin centroid di atas untuk memberi nama cluster Anda di 'app.py'")

except Exception as e:
    print(f"\n--- Terjadi Error ---")
    print(f"Error: {e}")