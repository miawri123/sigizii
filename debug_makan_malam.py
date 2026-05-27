# File: debug_makan_malam.py
# Tujuan: Mengisolasi dan mendiagnosis kegagalan pada pembuatan menu makan malam.

from core.calculator import hitung_kebutuhan_gizi
from core.recommender import muat_data_makanan, tentukan_batasan_porsi, optimalkan_porsi_makan
import pulp # Kita butuh ini untuk melihat status solver

print("--- MEMULAI SCRIPT DIAGNOSIS MAKAN MALAM ---")

# 1. DEFINISIKAN PROFIL PENGGUNA (Gunakan profil diet rendah kalori)
data_user_contoh = {
    "jenis_kelamin": "wanita", "berat_kg": 55, "tinggi_cm": 160,
    "umur_tahun": 25, "level_aktivitas": "rendah", "tujuan": "diet"
}
print(f"\nMenggunakan profil pengguna: {data_user_contoh['tujuan']}")

# 2. MUAT DATA MAKANAN
df_makanan = muat_data_makanan()
if df_makanan is None:
    print("\n--- GAGAL: Dataset tidak bisa dimuat. Hentikan diagnosis. ---")
    exit()

# 3. HITUNG KEBUTUHAN GIZI HARIAN
kebutuhan_harian = hitung_kebutuhan_gizi(**data_user_contoh)
print(f"\nTarget Harian: {kebutuhan_harian['kalori']} kkal, {kebutuhan_harian['protein_g']} g protein")

# 4. SIMULASIKAN LOGIKA KHUSUS UNTUK "MAKAN MALAM"
nama_porsi = 'makan_malam'
persen_porsi = 0.25
komposisi = {'Karbohidrat': 1, 'Protein Nabati': 1, 'Sayuran': 1}
tujuan = data_user_contoh['tujuan']

print(f"\n--- DIAGNOSIS UNTUK: {nama_porsi.upper()} ---")

target_gizi_porsi = {'kalori': kebutuhan_harian['kalori'] * persen_porsi}
if nama_porsi in ['sarapan', 'makan_siang', 'makan_malam']:
    target_gizi_porsi['protein_g'] = kebutuhan_harian['protein_g'] * persen_porsi

print(f"\nTarget Porsi Makan Malam:")
print(f"  - Kalori: ~{round(target_gizi_porsi['kalori'])} kkal")
print(f"  - Protein: ~{round(target_gizi_porsi.get('protein_g', 0))} g")

# Pilih kandidat makanan
kandidat_porsi = []
for kategori, jumlah in komposisi.items():
    target_kategori_di_csv = [kategori]
    if kategori == 'Protein Nabati': target_kategori_di_csv = ['Protein Nabati', 'Kacang', 'Biji']
    
    kandidat_tersedia = df_makanan[df_makanan['Kategori'].isin(target_kategori_di_csv)]
    if len(kandidat_tersedia) < jumlah:
        print(f"\n--- GAGAL: Tidak ditemukan bahan untuk kategori '{kategori}'. Hentikan diagnosis. ---")
        exit()
    
    if tujuan == 'diet':
        pilihan = kandidat_tersedia.sort_values(by='Kalori (kcal/100g)', ascending=True).head(jumlah)
    else:
        pilihan = kandidat_tersedia.sort_values(by='Kalori (kcal/100g)', ascending=False).head(jumlah)
    kandidat_porsi.extend(pilihan.to_dict(orient='records'))

print("\nBahan yang dipilih untuk dioptimalkan:")
for item in kandidat_porsi:
    min_p, max_p = tentukan_batasan_porsi(item)
    print(f"  - {item['Nama Makanan']} (Kategori: {item['Kategori']}, Kalori: {item['Kalori (kcal/100g)']}, Protein: {item['Protein (g/100g)']})")
    print(f"    Batasan Porsi: Min {min_p}g, Max {max_p}g")

# 5. MENCOBA MENJALANKAN OPTIMISASI (seperti di recommender.py)
print("\n--- MENJALANKAN SOLVER PuLP ---")
# Ini adalah duplikat dari fungsi optimalkan_porsi_makan untuk tujuan diagnosis
prob = pulp.LpProblem("DiagnosisProblem", pulp.LpMinimize)
gram_vars = pulp.LpVariable.dicts("Gram", [item['Nama Makanan'] for item in kandidat_porsi], lowBound=0, cat='Continuous')
nutrisi_per_gram = {item['Nama Makanan']: {'kalori': item['Kalori (kcal/100g)'] / 100, 'protein': item['Protein (g/100g)'] / 100} for item in kandidat_porsi}
prob += pulp.lpSum([nutrisi_per_gram[item['Nama Makanan']]['kalori'] * gram_vars[item['Nama Makanan']] for item in kandidat_porsi]) >= target_gizi_porsi['kalori'] * 0.80
prob += pulp.lpSum([nutrisi_per_gram[item['Nama Makanan']]['kalori'] * gram_vars[item['Nama Makanan']] for item in kandidat_porsi]) <= target_gizi_porsi['kalori'] * 1.25
if 'protein_g' in target_gizi_porsi and target_gizi_porsi['protein_g'] > 0:
    prob += pulp.lpSum([nutrisi_per_gram[item['Nama Makanan']]['protein'] * gram_vars[item['Nama Makanan']] for item in kandidat_porsi]) >= target_gizi_porsi['protein_g'] * 0.75
for item in kandidat_porsi:
    min_porsi, max_porsi = tentukan_batasan_porsi(item)
    prob += gram_vars[item['Nama Makanan']] >= min_porsi
    prob += gram_vars[item['Nama Makanan']] <= max_porsi
solver = pulp.PULP_CBC_CMD(msg=True) # msg=True untuk melihat detail proses solver
prob.solve(solver)

# 6. LAPORKAN HASILNYA
print("\n--- HASIL DIAGNOSIS ---")
status = pulp.LpStatus[prob.status]
print(f"Status dari Solver PuLP adalah: **{status}**")

if status == 'Optimal':
    print("✅ Solver berhasil menemukan solusi. Seharusnya tidak ada masalah.")
    for v in prob.variables():
        print(f"   - {v.name}: {v.varValue} gram")
else:
    print("❌ GAGAL: Solver tidak dapat menemukan solusi 'Optimal'. Inilah penyebab mengapa Makan Malam kosong.")
    print("   Alasan paling mungkin adalah kombinasi batasan (kalori, protein, min/max porsi) mustahil dipenuhi dengan bahan-bahan yang dipilih.")

print("\n--- SELESAI ---")