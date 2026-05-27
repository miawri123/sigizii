from flask import Flask, request, jsonify, render_template
from core.calculator import hitung_kebutuhan_gizi
from core.recommender import muat_data_makanan, rakit_menu_harian_dinamis
from surprise.dump import load
import sqlite3
import os
import joblib
import pandas as pd
from sklearn.preprocessing import StandardScaler

app = Flask(__name__)

# --- TAHAP 1: Memuat Data Makanan ---
print("Memuat dataset makanan ke dalam memori...")
df_makanan = muat_data_makanan()
if df_makanan is None:
    print("KRITIS: Aplikasi tidak dapat dimulai karena dataset tidak ditemukan atau error.")
    exit()

# --- TAHAP 2: Memuat Model ML dan Memberi Label ---
print("Memuat model machine learning (SVD)...")
prediction_model = None
try:
    model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'recommendation_model.pkl')
    _, prediction_model = load(model_path)
    print("Model SVD (rating) berhasil dimuat.")
except FileNotFoundError:
    print("PERINGATAN: File 'recommendation_model.pkl' tidak ditemukan. Rekomendasi tidak akan personal.")
except Exception as e:
    print(f"Error saat memuat model SVD: {e}")

print("Memuat model K-Means dan memberi label pada data makanan...")
try:
    kmeans_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kmeans_model.pkl')
    scaler_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'clustering_scaler.pkl')
    kmeans_model = joblib.load(kmeans_path)
    clustering_scaler = joblib.load(scaler_path)
    
    cluster_names = {
        0: "Protein Murni", 1: "Padat Energi", 2: "Karbohidrat Berserat",
        3: "Energi Cepat", 4: "Pengisi Volume", 5: "Sumber Lemak Sehat"
        # (Sesuaikan 6 nama ini berdasarkan output train_clustering_model.py)
    }
    
    features_cols = ['Kalori (kcal/100g)', 'Protein (g/100g)', 'Karbohidrat (g/100g)', 'Lemak (g/100g)']
    if 'Serat (g/100g)' in df_makanan.columns:
        features_cols.append('Serat (g/100g)')
    
    df_labeled = df_makanan.copy()
    df_labeled[features_cols] = df_labeled[features_cols].fillna(0) 
    features_data = df_labeled[features_cols]
    features_scaled = clustering_scaler.transform(features_data)
    
    df_labeled['Cluster'] = kmeans_model.predict(features_scaled)
    df_labeled['ClusterLabel'] = df_labeled['Cluster'].map(cluster_names).fillna('Umum')
    df_makanan = df_labeled
    print("Semua data makanan berhasil diberi label K-Means.")
    
except FileNotFoundError:
    print("PERINGATAN: Model K-Means tidak ditemukan. Makanan tidak akan diberi label.")
    df_makanan['ClusterLabel'] = 'Umum'
except Exception as e:
    print(f"Error saat memberi label K-Means: {e}")
    df_makanan['ClusterLabel'] = 'Umum'
# --- AKHIR TAHAP 2 ---


# --- TAHAP 3: Definisi Route ---
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/recommend', methods=['POST'])
def api_rekomendasi():
    if df_makanan is None:
        return jsonify({'error': 'Dataset makanan tidak tersedia.'}), 500
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        reroll = data.get('reroll', False)

        required_keys = ['jenis_kelamin', 'berat', 'tinggi', 'umur', 'aktivitas', 'tujuan']
        if not all(key in data for key in required_keys):
            return jsonify({'error': 'Data input tidak lengkap.'}), 400

        kebutuhan = hitung_kebutuhan_gizi(
            jenis_kelamin=data['jenis_kelamin'],
            berat_kg=float(data['berat']),
            tinggi_cm=float(data['tinggi']),
            umur_tahun=int(data['umur']),
            level_aktivitas=data['aktivitas'],
            tujuan=data['tujuan']
        )
        
        menu_harian = rakit_menu_harian_dinamis(
            kebutuhan, df_makanan, prediction_model, user_id, reroll
        )
        response = {'kebutuhan_harian': kebutuhan, 'rekomendasi_menu': menu_harian}
        return jsonify(response)
    except Exception as e:
        print(f"Terjadi error saat membuat rekomendasi: {e}")
        return jsonify({'error': f'Terjadi kesalahan di server: {e}'}), 500

@app.route('/rate', methods=['POST'])
def rate_food():
    try:
        data = request.get_json()
        user_id = data['user_id']
        nama_makanan = data['nama_makanan']
        rating = int(data['rating'])
        
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sigizi.db')
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO ratings (user_id, nama_makanan, rating) VALUES (?, ?, ?)",
                       (user_id, nama_makanan, rating))
        conn.commit()
        conn.close()
        return jsonify({'status': 'sukses', 'message': f"Rating dari {user_id} telah disimpan."})
    except Exception as e:
        print(f"Error saat menyimpan rating: {e}")
        return jsonify({'status': 'error', 'message': 'Gagal menyimpan rating.'}), 500

# Route /analysis dan /run_clustering sudah dihapus karena tidak diperlukan lagi

if __name__ == '__main__':
    app.run(debug=True)