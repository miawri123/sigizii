import pandas as pd
import os
import sqlite3
import pulp
import random
import numpy as np

# --- Bagian Setup ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def muat_data_makanan():
    """Memuat data makanan dari database SQLite."""
    try:
        db_path = os.path.join(BASE_DIR, 'sigizi.db')
        conn = sqlite3.connect(db_path)
        df = pd.read_sql_query("SELECT * FROM makanan", conn)
        conn.close()
        
        # Validasi kolom dasar
        required_cols = ['Nama Makanan', 'Kategori', 'Kalori (kcal/100g)', 'Protein (g/100g)', 'Karbohidrat (g/100g)', 'Lemak (g/100g)']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Tabel 'makanan' di database harus memiliki kolom '{col}'")
        
        # Pastikan kolom Serat ada, jika tidak tambahkan default 0
        if 'Serat (g/100g)' not in df.columns:
            print("Peringatan: Kolom 'Serat (g/100g)' tidak ada. Menggunakan 0 sebagai default.")
            df['Serat (g/100g)'] = 0
        df['Serat (g/100g)'] = df['Serat (g/100g)'].fillna(0) # Isi nilai Serat yang kosong
            
        print("Dataset makanan (dari database) berhasil dimuat.")
        return df
    except Exception as e:
        print(f"ERROR saat memuat data dari database: {e}")
        return None

def get_disliked_foods(user_id: str):
    """Mengambil daftar makanan yang pernah di-dislike oleh pengguna."""
    disliked = set()
    try:
        db_path = os.path.join(BASE_DIR, 'sigizi.db')
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT nama_makanan FROM ratings WHERE user_id = ? AND rating = -1", (user_id,))
        results = cursor.fetchall()
        conn.close()
        disliked = {row[0] for row in results}
    except Exception as e:
        print(f"Error saat mengambil disliked foods: {e}")
    return disliked

def prediksi_skor_kesukaan(user_id: str, model, df_makanan: pd.DataFrame):
    """Memprediksi skor kesukaan untuk semua makanan."""
    predictions = []
    for _, row in df_makanan.iterrows():
        nama_makanan = row['Nama Makanan']
        pred = model.predict(uid=user_id, iid=nama_makanan)
        predictions.append({'Nama Makanan': nama_makanan, 'skor_prediksi': pred.est})
    df_prediksi = pd.DataFrame(predictions)
    return df_prediksi.sort_values(by='skor_prediksi', ascending=False)

def tentukan_batasan_porsi(item: dict):
    """Menentukan batas porsi min/max yang wajar berdasarkan kategori."""
    kategori = item['Kategori']
    if kategori in ['Karbohidrat']: return (50, 300)
    elif kategori in ['Protein Hewani', 'Protein Nabati']: return (50, 350)
    elif kategori in ['Sayuran']: return (50, 400)
    elif kategori in ['Buah']: return (50, 500)
    elif kategori in ['Kacang', 'Biji']: return (10, 60)
    else: return (20, 200)

def optimalkan_porsi_makan(kandidat_makanan: dict, target_gizi: dict):
    """
    Versi optimisasi "Keranjang Belanja" yang andal.
    Memilih TEPAT SATU item terbaik dari setiap keranjang kategori.
    """
    prob = pulp.LpProblem("OptimasiPorsi", pulp.LpMinimize)
    
    food_vars = pulp.LpVariable.dicts("Pilihan", [f"{cat}_{i}" for cat, items in kandidat_makanan.items() for i, item in enumerate(items)], cat='Binary')
    gram_vars = pulp.LpVariable.dicts("Gram", [f"{cat}_{i}" for cat, items in kandidat_makanan.items() for i, item in enumerate(items)], lowBound=0, cat='Continuous')

    prob += 0, "Dummy objective"

    total_kalori = []
    total_protein = []

    for cat, items in kandidat_makanan.items():
        if items:
            prob += pulp.lpSum(food_vars[f"{cat}_{i}"] for i in range(len(items))) == 1

        for i, item in enumerate(items):
            var_name = f"{cat}_{i}"
            kalori_per_gram = item['Kalori (kcal/100g)'] / 100
            protein_per_gram = item['Protein (g/100g)'] / 100
            
            total_kalori.append(kalori_per_gram * gram_vars[var_name])
            total_protein.append(protein_per_gram * gram_vars[var_name])

            min_p, max_p = tentukan_batasan_porsi(item)
            prob += gram_vars[var_name] >= min_p * food_vars[var_name]
            prob += gram_vars[var_name] <= max_p * food_vars[var_name]
    
    tujuan = target_gizi.get('tujuan', 'seimbang')
    upper_bound = 1.05 if tujuan == 'diet' else 1.15

    prob += pulp.lpSum(total_kalori) >= target_gizi['kalori'] * 0.90
    prob += pulp.lpSum(total_kalori) <= target_gizi['kalori'] * upper_bound
    if 'protein_g' in target_gizi:
        prob += pulp.lpSum(total_protein) >= target_gizi['protein_g'] * 0.75

    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    
    hasil_menu = []
    if pulp.LpStatus[prob.status] == 'Optimal':
        for cat, items in kandidat_makanan.items():
            for i, item in enumerate(items):
                var_name = f"{cat}_{i}"
                if food_vars.get(var_name) and food_vars[var_name].varValue > 0.9:
                    gram = gram_vars[var_name].varValue
                    # item sudah berisi 'ClusterLabel' karena dari df_makanan
                    item_hasil = item.copy() 
                    item_hasil['Gram_Rekomendasi'] = round(gram)
                    hasil_menu.append(item_hasil)
    return hasil_menu

def rakit_menu_harian_dinamis(kebutuhan_gizi: dict, df_makanan: pd.DataFrame, model_svd, user_id: str, reroll: bool):
    """
    Merakit rencana menu dengan logika "Keranjang Belanja" yang andal
    DAN menggunakan df_makanan yang sudah ber-label.
    """
    if df_makanan is None: return {}

    is_personal = False
    # df_original sudah berisi label K-Means
    df_original = df_makanan.copy() 
    tujuan = kebutuhan_gizi.get('tujuan', 'seimbang')

    # --- TAHAP 1: PERSONALISASI SVD (RATING) ---
    if model_svd and user_id:
        try:
            model_svd.trainset.knows_user(model_svd.trainset.to_inner_uid(user_id))
            print(f"Memberikan rekomendasi personal untuk user: {user_id}")
            df_personal = prediksi_skor_kesukaan(user_id, model_svd, df_original)
            disliked = get_disliked_foods(user_id)
            if disliked:
                df_personal = df_personal[~df_personal['Nama Makanan'].isin(disliked)]
            # Gabungkan skor prediksi dengan df_makanan yang sudah ber-label
            df_makanan = pd.merge(df_personal, df_original.drop(columns=['skor_prediksi'], errors='ignore'), on='Nama Makanan', how='left')
            is_personal = True
        except ValueError:
            print(f"Pengguna baru terdeteksi ({user_id}). Memberikan rekomendasi umum.")
    
    # --- TAHAP 2: PEMBUATAN "KERANJANG BELANJA" ---
    keranjang_belanja = {}
    JUMLAH_PILIHAN_PER_KATEGORI = 5
    semua_kategori_dibutuhkan = ['Karbohidrat', 'Protein Hewani', 'Protein Nabati', 'Sayuran', 'Buah', 'Kacang', 'Biji']
    
    for kategori in semua_kategori_dibutuhkan:
        kandidat_tersedia = df_makanan[df_makanan['Kategori'] == kategori]
        if kandidat_tersedia.empty:
            kandidat_tersedia = df_original[df_original['Kategori'] == kategori]
        if kandidat_tersedia.empty:
            print(f"Peringatan Keras: Tidak ada bahan sama sekali untuk kategori '{kategori}'")
            continue

        pilihan_keranjang = None
        n_pilihan = min(JUMLAH_PILIHAN_PER_KATEGORI, len(kandidat_tersedia))
        if n_pilihan == 0: continue

        if reroll:
            pilihan_keranjang = kandidat_tersedia.sample(n=n_pilihan)
        else:
            if is_personal:
                pilihan_keranjang = kandidat_tersedia.head(n_pilihan)
            else:
                input_string = f"{user_id}{kebutuhan_gizi['kalori']}{tujuan}"
                seed = hash(input_string) % (2**32 - 1)
                pilihan_keranjang = kandidat_tersedia.sample(n=n_pilihan, random_state=seed)
        
        if not pilihan_keranjang.empty:
            keranjang_belanja[kategori] = pilihan_keranjang.to_dict(orient='records')

    # --- TAHAP 3: PERAKITAN MENU FINAL ---
    distribusi = {
        'sarapan': {'persen': 0.25, 'komposisi': ['Karbohidrat', 'Protein Hewani']},
        'makan_siang': {'persen': 0.40, 'komposisi': ['Karbohidrat', 'Protein Hewani', 'Sayuran']},
        'cemilan_siang': {'persen': 0.10, 'komposisi': ['Buah', 'Kacang']},
        'makan_malam': {'persen': 0.25, 'komposisi': ['Karbohidrat', 'Protein Nabati', 'Sayuran']}
    }
    
    menu_harian_final = {}
    for nama_porsi, detail in distribusi.items():
        target_gizi = {'kalori': kebutuhan_gizi['kalori'] * detail['persen'], 'tujuan': tujuan}
        if nama_porsi in ['sarapan', 'makan_siang', 'makan_malam']:
            target_gizi['protein_g'] = kebutuhan_gizi['protein_g'] * detail['persen']
        
        kandidat_untuk_solver = {}
        bahan_lengkap = True
        for kategori in detail['komposisi']:
            if kategori == 'Protein Nabati':
                candidates = keranjang_belanja.get('Protein Nabati', []) + keranjang_belanja.get('Kacang', []) + keranjang_belanja.get('Biji', [])
                if not candidates: bahan_lengkap = False; break
                kandidat_untuk_solver[kategori] = candidates
            elif kategori in keranjang_belanja and keranjang_belanja[kategori]:
                kandidat_untuk_solver[kategori] = keranjang_belanja[kategori]
            else:
                print(f"Peringatan: Bahan di keranjang tidak cukup untuk kategori '{kategori}' pada {nama_porsi}.")
                bahan_lengkap = False; break
        
        menu_optimal = optimalkan_porsi_makan(kandidat_untuk_solver, target_gizi) if bahan_lengkap else []
        total_kalori = sum((item['Kalori (kcal/100g)'] / 100) * item['Gram_Rekomendasi'] for item in menu_optimal)
        menu_harian_final[nama_porsi] = {'items': menu_optimal, 'total_kalori_porsi': round(total_kalori)}

    return menu_harian_final