import time
import threading
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

# --- DATABASE SIMULASI (Di Memory Server) ---
# Dalam aplikasi nyata, nilai ini diambil dari Database Cloud (TiDB/MySQL)
# Kita pakai Dictionary ini agar demo berjalan lancar & cepat tanpa config DB rumit.
data_store = {
    "master": 100,      # Server Utama (Misal: AWS US)
    "replica1": 100,    # Replica 1 (Misal: Server Jakarta)
    "replica2": 100,    # Replica 2 (Misal: Server Singapura)
    "logs": []          # Menyimpan riwayat aktivitas
}

# Fungsi untuk simulasi delay sinkronisasi (Eventual Consistency)
def sync_replicas_delayed():
    time.sleep(5)  # Tahan selama 5 detik (Sengaja dilambatkan)
    data_store["replica1"] = data_store["master"]
    data_store["replica2"] = data_store["master"]
    add_log("SYSTEM", "Sinkronisasi Eventual Selesai. Semua server konsisten.")

def add_log(server, message):
    timestamp = time.strftime("%H:%M:%S")
    data_store["logs"].insert(0, f"[{timestamp}] [{server}] {message}")
    if len(data_store["logs"]) > 10: # Batasi cuma 10 log terakhir
        data_store["logs"].pop()

@app.route('/')
def index():
    return render_template('dashboard.html')

# API untuk update data dashboard secara real-time (AJAX)
@app.route('/api/status')
def get_status():
    return jsonify(data_store)

# API: STRONG CONSISTENCY (Semua update barengan, user nunggu loading)
@app.route('/api/buy_strong', methods=['POST'])
def buy_strong():
    if data_store["master"] > 0:
        # 1. Kunci & Update Master
        data_store["master"] -= 1
        
        # 2. Update Replica (Langsung saat itu juga)
        data_store["replica1"] = data_store["master"]
        data_store["replica2"] = data_store["master"]
        
        add_log("STRONG", "Transaksi Sukses. Data direplikasi instan ke semua node.")
        time.sleep(1) # Simulasi loading network sedikit
        return jsonify({"status": "success", "mode": "Strong"})
    else:
        return jsonify({"status": "error", "msg": "Tiket Habis!"})

# API: EVENTUAL CONSISTENCY (Master update, Replica nyusul nanti)
@app.route('/api/buy_eventual', methods=['POST'])
def buy_eventual():
    if data_store["master"] > 0:
        # 1. Update Master Saja
        data_store["master"] -= 1
        add_log("EVENTUAL", "Transaksi diterima di Master. Replikasi tertunda...")
        
        # 2. Jalankan background thread untuk update replica nanti (5 detik lagi)
        thread = threading.Thread(target=sync_replicas_delayed)
        thread.start()
        
        # 3. Langsung jawab user tanpa nunggu replica
        return jsonify({"status": "success", "mode": "Eventual"})
    else:
        return jsonify({"status": "error", "msg": "Tiket Habis!"})

@app.route('/api/reset', methods=['POST'])
def reset_data():
    data_store["master"] = 100
    data_store["replica1"] = 100
    data_store["replica2"] = 100
    data_store["logs"] = []
    add_log("SYSTEM", "System Reset. Stok kembali ke 100.")
    return jsonify({"status": "reset"})

if __name__ == '__main__':
    app.run(debug=True)