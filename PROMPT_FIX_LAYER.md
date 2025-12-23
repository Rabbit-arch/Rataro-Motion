# 🤖 Prompt: Fix Motion Recorder Logic (True Layering & Safe Mapping)

**Role:** Bertindaklah sebagai Senior Python Developer yang ahli dalam *Signal Processing* untuk Robotika.

**Context:**
Saya sedang memperbaiki software "Rataro Motion Studio".
Saat ini terdapat **BUG FATAL** pada logika penyimpanan data:
1.  **Sequential Error:** Jika saya merekam gerakan "Tangan" setelah "Kaki", gerakan Tangan ditaruh di *bawah* (append), sehingga robot menunggu kaki selesai baru tangan bergerak. Seharusnya gerakan digabung (merge) agar jalan bersamaan.
2.  **Stiff Motion:** Gerakan robot patah-patah karena kurangnya interpolasi.

**Task:**
Tolong tulis ulang (Rewrite) method `save_layer()` dan helper function `resize_array` di dalam class `MotionRecorder`.

**Spesifikasi Logika (Wajib):**

### 1. Forced Smoothing (Cubic Spline)
Setiap kali tombol Save ditekan:
* Ambil data rekaman mentah.
* Lakukan **Upsampling 5x** (misal 10 frame -> 50 frame) menggunakan `scipy.interpolate.CubicSpline`.
* Ini wajib dilakukan agar gerakan halus.

### 2. True Layering (Smart Merge)
Jangan gunakan `.append()`. Gunakan logika **Overwrite Columns**:
* **Load Master:** Ambil data project yang sudah ada (jika ada).
* **Auto-Stretch:** Bandingkan durasi Layer Baru vs Master. Resize array yang lebih pendek agar sama dengan yang terpanjang (interpolasi linear cukup untuk resize).
* **Column Injection:** Timpa data Master **HANYA** pada kolom servo yang sedang aktif (Active Indices) saat perekaman ini. Kolom lain jangan disentuh.

### 3. Safety Clipping (UPDATED HARDWARE MAP)
Terapkan batas nilai servo (`np.clip`) berdasarkan urutan array robot saya:
* **Index 0 sampai 15** (ID 5-19, XM430): Limit **0 - 4095**.
* **Index 16 sampai 28** (ID 20-32, XL-320): Limit **0 - 1023**.
    *(Catatan: Index 16 adalah batas awal Servo XL-320).*

**Input Code Snippet (Target Perbaikan):**

```python
    def save_layer(self):
        # ... (Logika lama yang salah, tolong ganti total) ...
        pass