# PANDUAN PENGGUNAAN RATARO MOTION STUDIO

Dokumen ini berisi panduan lengkap instalasi, penggunaan (termasuk fitur baru Multi-Track Layering), dan cara kerja sistem Rataro Motion Studio.

## 1. Panduan Instalasi & Setup

Program ini mendukung instalasi Online maupun Offline (cocok untuk lab tanpa internet).

### Langkah 1: Instalasi Python (Wajib)
1.  Unduh Python (versi 3.9 - 3.11) dari web resmi.
2.  Install Python dan **WAJIB CENTANG "Add Python to PATH"**.
3.  Verifikasi dengan membuka terminal (CMD) dan ketik `python --version`.

### Langkah 2: Instalasi Library & Tesseract OCR

#### METODE A: Online (Jika ada Internet)
Buka terminal dan ketik:
```bash
pip install -r requirements.txt
```
*Catatan: Anda tetap perlu menginstall Tesseract OCR secara manual jika belum ada.*

#### METODE B: OFFLINE (Tanpa Internet)
Gunakan metode ini jika PC target terisolasi dari internet.

**Tahap 1: Persiapan (Di PC yang ada Internet)**
1.  Download installer **Tesseract OCR** (`tesseract-ocr-w64-setup-5.5.0.20241111.exe`) dari GitHub.
2.  Letakkan file `.exe` tersebut ke dalam folder `packages`.
3.  Jalankan `1_siapkan_offline.bat`. Script akan mendownload semua library Python ke folder `packages`.
4.  Copy satu folder proyek ini ke PC target.

**Tahap 2: Instalasi (Di PC Target Offline)**
1.  Jalankan `2_install_offline.bat`.
2.  Script akan otomatis:
    *   Menginstall library Python.
    *   **Menginstall Tesseract OCR** secara silent (background).

### Langkah 3: Upload Firmware Baru
1.  Buka folder `RataroArduino_CobaHasilRekaman_Body`.
2.  Buka file `.ino` dengan OpenCM IDE.
3.  Upload ke robot.
    *   *Fitur Baru*: Robot akan diam 3 detik saat dinyalakan (Soft-Start) untuk keamanan.

---

## 2. Cara Menggunakan (Workflow Baru)

### Konsep Baru: Project & Layering
Sistem baru menggunakan **Nama Project**. Satu file project (`.json`) bisa terdiri dari gabungan rekaman Kaki, Tangan, dan Kepala yang direkam terpisah.

### Workflow Merekam
1.  **Buka Aplikasi**: Jalankan `AT_Run_App.bat` atau `python RataroPython_MulaiRekam_Body1.py`.
2.  **Connect**: Pilih COM Port dan klik Connect.
3.  **Step 1: Buat/Pilih Project**
    *   Isi kotak **Project Name** (misal: `JalanSantai`).
    *   *Tips*: Jika nama project sudah ada, sistem akan meload data lama dan menggabungkannya dengan rekaman baru.
4.  **Step 2: Rekam Layer Pertama (Misal: KAKI)**
    *   Pilih **BODY PART: KAKI**.
    *   Klik **REC (Z)** dan gerakkan kaki robot.
    *   Klik **STOP (Z)**.
    *   Klik **SAVE (S)**.
    *   *Hasil*: File `JalanSantai.json` dibuat. Master berisi gerakan Kaki.
5.  **Step 3: Rekam Layer Kedua (Misal: TANGAN)**
    *   Pilih **BODY PART: TANGAN**.
    *   Klik **REC (Z)**. Lakukan gerakan tangan yang sesuai. Durasi tidak harus sama persis dengan kaki.
    *   Klik **STOP (Z)**.
    *   Klik **SAVE (S)**.
    *   *Hasil*: Sistem otomatis **menyamakan durasi (stretching)** rekaman tangan agar pas dengan kaki, lalu menggabungkannya ke `JalanSantai.json`.
6.  **Step 4: Export ke Robot**
    *   Pilih file `.ino` tujuan di dialog box.
    *   Data gabungan (Kaki + Tangan) akan diekspor menjadi Array C++.

---

## 3. Fitur Firmware Baru (Di Robot)

### Soft-Start (Anti-Jerk)
Saat robot dinyalakan atau di-reset:
*   Robot akan membaca posisi servo saat ini.
*   Robot akan bergerak **sangat perlahan (3 detik)** menuju posisi awal animasi.
*   *Tujuan*: Mencegah robot "melompat" atau jatuh jika posisi awal animasi berbeda jauh dengan posisi saat ini.

### S-Curve Motion (Gerakan Organik)
Gerakan robot tidak lagi kaku (linear).
*   **Akselerasi**: Robot mulai bergerak pelan, lalu cepat, lalu pelan lagi saat berhenti.
*   **Hasil**: Gerakan terlihat lebih natural seperti manusia.

### Dynamic Speed
Anda bisa merekam gerakan lambat dan cepat dalam satu animasi. Sistem akan merekam **durasi per frame** dan robot akan memainkannya sesuai kecepatan asli tangan Anda.

---

## 4. Troubleshooting
*   **Tesseract Not Found**: Pastikan Tesseract terinstall di `C:\Program Files\Tesseract-OCR\tesseract.exe` atau tambahkan ke PATH Windows.
*   **Robot Tidak Bergerak Halus**: Coba rekam ulang dengan gerakan lebih stabil. Smart Smoothing akan otomatis membantu menghaluskan getaran kecil.
*   **Durasi Layer Tidak Pas**: Sistem otomatis melakukan *stretching*. Jika rekaman tangan 5 detik tapi kaki 10 detik, gerakan tangan akan diperlambat 2x lipat. Usahakan durasi rekaman tangan dan kaki mirip secara manual agar hasil natural.
