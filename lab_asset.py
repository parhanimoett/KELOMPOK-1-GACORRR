from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
import database as db
import csv
from io import StringIO

app = Flask(__name__)

# Kunci rahasia untuk mengamankan session login pengguna
app.secret_key = "kunci_rahasia_lab_asset_aman"

# Menjalankan fungsi inisialisasi database saat aplikasi pertama kali dijalankan
db.init_db()

@app.route('/')
def home():
    # Halaman utama aplikasi
    # Mengecek apakah pengguna sudah login atau belum
    # Jika sudah login diarahkan ke dashboard
    # Jika belum login diarahkan ke halaman login
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login')
def login():
    # Menampilkan halaman login
    # Jika pengguna sudah login maka langsung diarahkan ke dashboard
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/login_auth', methods=['POST'])
def login_auth():
    # Memproses data login yang dikirim dari form
    # Memeriksa kecocokan username dan password pada database
    username = request.form['username']
    password = request.form['password']
    
    conn = db.get_db_connection()
    user = conn.execute(
        'SELECT * FROM users WHERE username = ? AND password = ?',
        (username, password)
    ).fetchone()
    conn.close()
    
    # Jika data ditemukan maka buat session login
    if user:
        session['username'] = user['username']
        session['role'] = user['role']
        return redirect(url_for('dashboard'))
    else:
        # Jika login gagal tampilkan pesan kesalahan
        flash('Username atau Password salah!')
        return redirect(url_for('login'))

@app.route('/logout')
def logout():
    # Menghapus seluruh data session pengguna
    # Digunakan untuk proses logout agar pengguna keluar dari sistem
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    # Halaman dashboard utama sistem inventaris
    # Hanya bisa diakses oleh pengguna yang sudah login
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # Menjalankan fitur pencarian aset jika form pencarian digunakan
    if request.method == 'POST':
        assets = db.search_assets(
            request.form['kategori_cari'],
            request.form['kata_kunci']
        )
    else:
        # Menampilkan seluruh data aset jika tidak ada pencarian
        assets = db.get_all_assets()
        
    # Mengambil data statistik untuk kartu ringkasan dan grafik dashboard
    stats = db.get_laporan_data()
    
    # Mengirim data aset dan statistik ke halaman dashboard
    return render_template(
        'dashboard.html',
        role=session['role'],
        assets=assets,
        stats=stats
    )

@app.route('/tambah', methods=['GET', 'POST'])
def tambah():
    # Fitur menambahkan aset baru
    # Hanya dapat diakses oleh pengguna dengan role admin
    if 'username' not in session:
        return redirect(url_for('login'))

    if 'role' not in session or session['role'] != 'admin':
        return "Akses Ditolak. Hanya Admin yang bisa menambah aset."
        
    if request.method == 'POST':
        # Menyimpan data aset baru ke database
        conn = db.get_db_connection()
        conn.execute(
            '''
            INSERT INTO assets
            (nama_barang, kategori, jumlah_total, kondisi_baik, kondisi_rusak, lokasi)
            VALUES (?, ?, ?, ?, ?, ?)
            ''',
            (
                request.form['nama_barang'],
                request.form['kategori'],
                int(request.form['jumlah_total']),
                int(request.form['kondisi_baik']),
                int(request.form['kondisi_rusak']),
                request.form['lokasi']
            )
        )
        conn.commit()
        return redirect(url_for('dashboard'))

    # Menampilkan form tambah aset
    return render_template(
        'form_aset.html',
        action="Tambah",
        asset=None
    )

@app.route('/update/<int:id>', methods=['GET', 'POST'])
def update(id):
    # Fitur memperbarui data aset berdasarkan ID
    # Pengguna dapat mengubah jumlah aset, kondisi, dan lokasi
    if 'username' not in session:
        return redirect(url_for('login'))
    
    conn = db.get_db_connection()

    if request.method == 'POST':
        # Menyimpan perubahan data aset ke database
        conn.execute(
            '''
            UPDATE assets
            SET jumlah_total=?, kondisi_baik=?, kondisi_rusak=?, lokasi=?
            WHERE id=?
            ''',
            (
                int(request.form['jumlah_total']),
                int(request.form['kondisi_baik']),
                int(request.form['kondisi_rusak']),
                request.form['lokasi'],
                id
            )
        )
        conn.commit()
        return redirect(url_for('dashboard'))
        
    # Mengambil data aset yang akan diedit
    asset = conn.execute(
        'SELECT * FROM assets WHERE id = ?',
        (id,)
    ).fetchone()

    # Menampilkan form edit aset
    return render_template(
        'form_aset.html',
        action="Update",
        asset=asset
    )

@app.route('/hapus/<int:id>')
def hapus(id):
    # Fitur menghapus data aset berdasarkan ID
    # Hanya admin yang memiliki hak akses untuk menghapus data
    if 'username' not in session:
        return redirect(url_for('login'))

    if 'role' not in session or session['role'] != 'admin':
        return "Akses Ditolak."
        
    conn = db.get_db_connection()
    conn.execute(
        'DELETE FROM assets WHERE id = ?',
        (id,)
    )
    conn.commit()

    return redirect(url_for('dashboard'))

@app.route('/laporan')
def laporan():
    # Menampilkan halaman laporan inventaris aset
    # Berisi data statistik yang diambil dari database
    if 'username' not in session:
        return redirect(url_for('login'))
        
    data_laporan = db.get_laporan_data()

    return render_template(
        'laporan.html',
        data=data_laporan
    )

@app.route('/export_csv')
def export_csv():
    # Mengekspor seluruh data aset ke dalam file CSV
    # File akan otomatis diunduh oleh pengguna
    if 'username' not in session:
        return redirect(url_for('login'))
        
    assets = db.get_all_assets()
    
    # Membuat file CSV sementara di memori
    si = StringIO()
    cw = csv.writer(si)
    
    # Menulis header kolom CSV
    cw.writerow([
        'ID',
        'Nama Barang',
        'Kategori',
        'Jumlah Total',
        'Kondisi Baik',
        'Kondisi Rusak',
        'Lokasi'
    ])
    
    # Menulis seluruh data aset ke file CSV
    for a in assets:
        cw.writerow([
            a['id'],
            a['nama_barang'],
            a['kategori'],
            a['jumlah_total'],
            a['kondisi_baik'],
            a['kondisi_rusak'],
            a['lokasi']
        ])
        
    # Mengirim file CSV agar dapat diunduh oleh browser
    output = Response(
        si.getvalue(),
        mimetype='text/csv'
    )

    output.headers["Content-Disposition"] = \
        "attachment; filename=laporan_aset.csv"

    return output

if __name__ == '__main__':
    # Menjalankan aplikasi Flask dalam mode debug
    # Mode debug memudahkan proses pengembangan dan pengujian
    app.run(debug=True)