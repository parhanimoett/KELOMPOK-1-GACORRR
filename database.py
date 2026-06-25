import sqlite3

# ==========================================
# MODUL DATABASE LAB-ASSET
# ==========================================

# 1. Fungsi Koneksi Database
def get_db_connection():
    conn = sqlite3.connect('lab_asset.db')
    conn.row_factory = sqlite3.Row
    return conn

# 2. Fungsi Inisialisasi Database (Buat tabel & user default)
def init_db():
    conn = get_db_connection()
    conn.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, 
                        username TEXT, password TEXT, role TEXT)''')
                        
    conn.execute('''CREATE TABLE IF NOT EXISTS assets (
                        id INTEGER PRIMARY KEY AUTOINCREMENT, 
                        nama_barang TEXT, kategori TEXT, jumlah_total INTEGER, 
                        kondisi_baik INTEGER, kondisi_rusak INTEGER, lokasi TEXT)''')
    
    # Input user default jika masih kosong
    cur = conn.cursor()
    cur.execute('SELECT * FROM users')
    if not cur.fetchall():
        conn.execute("INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin')")
        conn.execute("INSERT INTO users (username, password, role) VALUES ('asisten', 'asisten123', 'asisten')")
        conn.commit()
    conn.close()

# 3. Fungsi Mengambil Semua Aset
def get_all_assets():
    conn = get_db_connection()
    assets = conn.execute('SELECT * FROM assets').fetchall()
    conn.close()
    return assets

# 4. Fungsi Menghitung Laporan (Menggunakan Perulangan)
def get_laporan_data():
    assets = get_all_assets()
    total_semua = 0
    total_baik = 0
    total_rusak = 0
    
    for row in assets:
        total_semua += row['jumlah_total']
        total_baik += row['kondisi_baik']
        total_rusak += row['kondisi_rusak']
        
    persentase_rusak = (total_rusak / total_semua * 100) if total_semua > 0 else 0
    
    return {
        'total': total_semua,
        'baik': total_baik,
        'rusak': total_rusak,
        'persentase': round(persentase_rusak, 2)
    }

# 5. Fungsi Pencarian Aset (Menggunakan Percabangan)
def search_assets(kategori_cari, kata_kunci):
    conn = get_db_connection()
    if kategori_cari == 'lokasi':
        query = "SELECT * FROM assets WHERE lokasi LIKE ?"
    else:
        query = "SELECT * FROM assets WHERE nama_barang LIKE ?"
        
    assets = conn.execute(query, ('%' + kata_kunci + '%',)).fetchall()
    conn.close()
    return assets

# 6. Fungsi Reset ID Database (Fungsi Tambahan)
# Opsional: Digunakan jika ingin menghapus SEMUA data dan mulai dari ID 1 lagi
def reset_tabel_aset():
    conn = get_db_connection()
    conn.execute('DELETE FROM assets') # Hapus semua isi data aset
    conn.execute("DELETE FROM sqlite_sequence WHERE name='assets'") # Reset hitungan ID ke 0
    conn.commit()
    conn.close()