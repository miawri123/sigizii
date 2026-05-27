# File: core/calculator.py
# Tujuan: Berisi semua fungsi logika untuk menghitung kebutuhan gizi.

def hitung_bmr(jenis_kelamin: str, berat_kg: float, tinggi_cm: float, umur_tahun: int) -> float:
    """Menghitung Basal Metabolic Rate (BMR) menggunakan formula Mifflin-St Jeor."""
    if jenis_kelamin.lower() not in ['pria', 'wanita']:
        raise ValueError("Jenis kelamin harus 'pria' atau 'wanita'")
    if jenis_kelamin.lower() == 'pria':
        s = 5
    else:  # wanita
        s = -161
    bmr = (10 * berat_kg) + (6.25 * tinggi_cm) - (5 * umur_tahun) + s
    return bmr

def hitung_tdee(bmr: float, level_aktivitas: str) -> float:
    """Menghitung Total Daily Energy Expenditure (TDEE)."""
    faktor_aktivitas = {
        'rendah': 1.3,       # Sedikit atau tanpa olahraga, kerja kantoran
        'sedang': 1.55,      # Olahraga sedang 3-5 hari/minggu
        'tinggi': 1.8        # Olahraga berat 6-7 hari/minggu
    }
    faktor = faktor_aktivitas.get(level_aktivitas.lower())
    if faktor is None:
        raise ValueError("Level aktivitas harus 'rendah', 'sedang', atau 'tinggi'")
    tdee = bmr * faktor
    return tdee

def hitung_kebutuhan_gizi(jenis_kelamin: str, berat_kg: float, tinggi_cm: float, umur_tahun: int, level_aktivitas: str, tujuan: str) -> dict:
    """Fungsi utama untuk mengkalkulasi kebutuhan kalori dan makronutrien harian."""
    bmr = hitung_bmr(jenis_kelamin, berat_kg, tinggi_cm, umur_tahun)
    tdee = hitung_tdee(bmr, level_aktivitas)
    
    # Menambahkan 'tujuan' ke dalam hasil untuk digunakan oleh recommender
    kebutuhan = {'tujuan': tujuan}
    
    if tujuan.lower() == 'diet':
        target_kalori = tdee - 400
        distribusi = {'protein': 0.30, 'karbo': 0.40, 'lemak': 0.30}
    elif tujuan.lower() == 'membangun otot':
        target_kalori = tdee + 400
        distribusi = {'protein': 0.30, 'karbo': 0.50, 'lemak': 0.20}
    elif tujuan.lower() == 'seimbang':
        target_kalori = tdee
        distribusi = {'protein': 0.20, 'karbo': 0.50, 'lemak': 0.30}
    else:
        raise ValueError("Tujuan harus 'diet', 'membangun otot', atau 'seimbang'")
        
    protein_gram = (target_kalori * distribusi['protein']) / 4
    karbo_gram = (target_kalori * distribusi['karbo']) / 4
    lemak_gram = (target_kalori * distribusi['lemak']) / 9
    
    kebutuhan.update({
        'kalori': round(target_kalori),
        'protein_g': round(protein_gram),
        'karbohidrat_g': round(karbo_gram),
        'lemak_g': round(lemak_gram)
    })
    return kebutuhan
