# SPESIFIKASI TEKNIS: PROGRAM PEREKAMAN FULL BODY (RATARO MOTION STUDIO)

Dokumen ini berisi spesifikasi teknis lengkap dari sistem "Rataro Motion Studio", yang telah diperbarui dengan fitur Multi-Track Layering, Penyimpanan JSON, dan Firmware Safety.

## 1. Ikhtisar Sistem (System Overview)

Sistem ini adalah **Motion Capture & Playback Studio** untuk robot humanoid (29 DOF). Sistem ini telah berevolusi dari perekaman sekuensial sederhana menjadi sistem **Multi-Track Layering** (seperti studio musik digital), memungkinkan pengguna untuk merekam bagian tubuh secara terpisah (misal: Kaki dulu, lalu Tangan) dan menggabungkannya menjadi satu gerakan utuh.

### Arsitektur Utama
*   **Host (PC - Python)**: Mengelola proyek, logic perekaman layer, merging (penggabungan), visualisasi, dan penyimpanan database gerakan (JSON + C++ Export).
*   **Target (Robot - Arduino)**: Menjalankan firmware C++ dengan fitur keselamatan (Soft-Start) dan profil gerakan organik (S-Curve) untuk memutar hasil rekaman.
*   **Jembatan Komunikasi**: Serial (UART) via USB.

---

## 2. Struktur Direktori & File

```text
Program Perekaman Full Body KAKI TANGAN/
├── RataroPython_MulaiRekam_Body1.py    # [CORE] Script Utama (Multi-Track Recorder & GUI)
├── [ProjectName].json                  # [DATABASE] File master project (disimpan otomatis)
├── PANDUAN_PENGGUNAAN.md               # Dokumentasi User
├── requirements.txt                    # Dependensi Python
├── 1_siapkan_offline.bat               # Script persiapkan installer offline
├── 2_install_offline.bat               # Script instalasi offline
│
├── RataroArduino_MulaiRekaman_Body/    # [FIRMWARE] Mode Perekaman (Baca Sensor)
│   └── RataroArduino_MulaiRekaman_Body.ino
│
├── RataroArduino_CobaHasilRekaman_Body/# [FIRMWARE] Mode Playback
│   ├── RataroArduino_CobaHasilRekaman_Body.ino  # Main sketch + Data Array Export
│   ├── main_Logic.ino                           # Logika Loop, Soft-Start, Dynamic Timing
│   └── motionPagePlay.ino                       # Interpolasi S-Curve & Protokol Servo
│
└── ROBOTIS/                            # Utilitas IDE Robotis
```

---

## 3. Spesifikasi Software (PC Side - Python)

### Entry Point: `RataroPython_MulaiRekam_Body1.py`

#### Fitur Baru: Multi-Track Layering System
1.  **Project-Based Storage**:
    *   Setiap gerakan disimpan sebagai file **JSON** terpisah (`nama_gerakan.json`).
    *   Struktur JSON menyimpan **Master Data** yang berisi gabungan dari semua layer yang telah direkam.
2.  **Smart Merging & Resizing**:
    *   Saat layer baru disimpan (misal: Tangan), jika durasinya berbeda dengan Master Layer (misal:  Kaki), sistem otomatis melakukan **Interpolasi (Stretching/Resizing)** agar jumlah frame sama.
    *   Sistem hanya menimpa (overwrite) kolom servo yang sedang Aktif (Mode Perekaman). Data servo lain dibiarkan utuh.
    *   *Contoh*: Jika Mode = "TANGAN KANAN", maka nilai servo KAKI di Master tidak akan berubah meskipun di-merge.
3.  **JSON Structure**:
    ```json
    {
      "project_name": "jalan_santai",
      "frames": [[2048, ...], [2050, ...]], // Array 2D (Frame x 29 Servo)
      "durations": [200, 200, ...]          // Array 1D (Durasi per frame dalam ms)
    }
    ```

#### Fitur Dasar (Dipertahankan):
*   **Smart Smoothing**: Menggunakan `Cubic Spline` (`scipy.interpolate`) untuk menghaluskan getaran tangan saat merekam.
*   **Safety Clipping**: Nilai servo dibatasi 0-4096.
*   **Auto-Export**: Hasil merge JSON diekspor ke file `.ino` dalam format Array C++ 30 Kolom.

---

## 4. Spesifikasi Firmware (Robot Side - Arduino/C++)

### A. Mode Playback (`RataroArduino_CobaHasilRekaman_Body`)
Firmware playback telah dirombak total untuk keamanan dan kualitas gerakan.

#### Fitur Baru:
1.  **Soft-Start (Safety Feature)**:
    *   Saat robot pertama kali dinyalakan, ia tidak langsung melompat ke posisi awal (yang bisa merusak gear).
    *   **Logic**: Membaca posisi *realtime* sensor saat ini -> Bergerak perlahan (3 detik) menuju Frame 1 animasi.
2.  **Organic Motion Profile (S-Curve)**:
    *   Menggantikan gerakan Linear yang kaku.
    *   Menggunakan rumus matematik: `weight = 0.5 * (1.0 - cos(PI * progress))`.
    *   **Hasil**: Robot bergerak dengan akselerasi halus di awal dan deselerasi di akhir (Ease-In-Out).
3.  **Dynamic Timing**:
    *   Loop utama membaca **Kolom ke-30** dari array data.
    *   Kolom ini berisi durasi (dalam milidetik) untuk frame tersebut.
    *   Memungkinkan gerakan cepat dan lambat dalam satu sekuens animasi.

#### Struktur Data (C++ Array):
Data kini memiliki **30 Kolom** (sebelumnya 29).
*   **Kolom 0-28**: Posisi Servo (29 DOF).
*   **Kolom 29**: Durasi Frame (milidetik).

---

## 5. Protokol Data & Hardware Map

### Mapping Servo (29 DOF)
| Index Array | ID Servo | Bagian Tubuh (Grup) |
| :--- | :--- | :--- |
| 0 - 11 | 5 - 16 | KAKI (Kanan/Kiri) |
| 12 - 13 | 1, 17 | PINGGANG |
| 14 - 15 | 18, 19 | BAHU (Kiri/Kanan) |
| 16 - 25 | 20 - 29 | TANGAN (Lengan/Siku) |
| 26 - 28 | 30 - 32 | LEHER / KEPALA |
| **29 (BARU)** | **N/A** | **DURASI FRAME (ms)** |

### Alur Kerja Layering (Workflow)
1.  **User**: Input nama project "Walk1".
2.  **Record (Layer 1)**: User merekam KAKI (10 detik, ~150 frame). Save.
    *   *System*: Membuat `Walk1.json`. Master = Data Kaki.
3.  **Record (Layer 2)**: User merekam TANGAN (mungkin cuma 8 detik, ~120 frame). Save.
    *   *System*: 
        1.  Load `Walk1.json`.
        2.  Detect durasi beda.
        3.  **Stretch** data Tangan dari 120 -> 150 frame (interpolasi).
        4.  **Inject** kolom Tangan ke Master.
        5.  Save JSON baru & Export ke `.ino`.

## 6. Catatan Khusus Developer
*   **Math Library**: Firmware Arduino WAJIB menyertakan `#include <math.h>` untuk fungsi `cos()`.
*   **Float Casting**: Perhitungan S-Curve menggunakan `float`, namun output ke servo harus `int`. *Explicit casting* diperlukan untuk menghindari error kompilasi.
*   **Safety Loop**: Saat looping array data di Arduino, pastikan `i < 29` (bukan 30), agar Data Durasi (Index 29) tidak dikirim sebagai posisi ke servo hantu.
