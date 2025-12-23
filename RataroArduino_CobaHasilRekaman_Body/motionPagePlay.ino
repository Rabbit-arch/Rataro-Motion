#include <math.h> // Required for cos()

void MotionPagePlay(word *wGoalPos, word wTimeMill, word wPauseTime) {
  if (wPauseTime > 0)
    delay(wPauseTime);

  // Hitung jumlah langkah (menggunakan 17ms atau angka lain sesuai kebutuhan)
  word wNumOfStep = wTimeMill / 29;
  word wCount;
  int i = 0;
  int j = 1;

  for (wCount = 0; wCount <= wNumOfStep; wCount++) { // Changed < to <= to ensure final frame is reached
    // 1. Kalkulasi Interpolasi Gerakan (S-CURVE)
    
    // Progress dari 0.0 hingga 1.0
    float progress = (float)wCount / (float)wNumOfStep;
    
    // Rumus S-Curve (Cosine Ease-In-Out)
    // weight akan bergerak halus dari 0.0 ke 1.0
    float weight = 0.5 * (1.0 - cos(PI * progress));

    for (i = 0; i < 29; i++) { // Limit to 29 Servos (Ignore Index 29/Duration)
      if (wGoalPos[i] > 2000) { 
          // Masking: Abaikan nilai > 2000
          GoalPos[i] = PrevGoalPos[i];
      } else {
          // Linear: GoalPos[i] = Prev + (Diff * wCount / wNumOfStep)
          // S-Curve: GoalPos[i] = Prev + (Diff * weight)
          
          int diff = (int)wGoalPos[i] - (int)PrevGoalPos[i];
          GoalPos[i] = (int)(PrevGoalPos[i] + (diff * weight));
      }
    }
    delay(29); // STABILITY FIX: Wajib ada delay agar timing wNumOfStep valid

    // 2. Mapping Data ke SyncPage (PERBAIKAN LOGIKA DISINI)
    i = 0; // Reset index data GoalPos

    // PERBAIKAN: Isi SyncPage2 DULUAN (karena SyncPage2 berisi ID[0] s.d ID[3])
    // SyncPage2 memiliki 16 servo (48 byte data: 16 servo * 3 byte)
    // SyncPage2 (ID 0-15 di array ID -> Milik Dxl2)
    for (j = 1; j <= 48; j += 3) {
      SyncPage2[j] = GoalPos[i];
      i++;
    }

    // PERBAIKAN: Baru isi SyncPage1 (karena SyncPage1 berisi ID[4] s.d ID[16])
    // SyncPage1 memiliki 13 servo (39 byte data: 13 servo * 3 byte)
    // SyncPage1 (ID 16-28 di array ID -> Milik Dxl1)
    for (j = 1; j <= 39; j += 3) {
      SyncPage1[j] = GoalPos[i];
      i++;
    }

    // 3. Eksekusi Gerakan (PERBAIKAN PROTOKOL DISINI)
    // Pastikan PacketType diset sebelum kirim
    Dxl2.setPacketType(DXL_PACKET_TYPE1); // Untuk MX/AX (ID 1-19)
    Dxl1.setPacketType(DXL_PACKET_TYPE2); // Untuk XL-320 (ID 20+)

    // PERBAIKAN: Dxl2 kirim SyncPage2, Dxl1 kirim SyncPage1
    // SyncPage2 isinya ID 1,17,18,19 -> Milik Dxl2
    Dxl2.syncWrite(30, 2, SyncPage2, 48);

    // SyncPage1 isinya ID 20+ -> Milik Dxl1
    Dxl1.syncWrite(30, 2, SyncPage1, 39);
  }

  // Simpan posisi terakhir untuk gerakan selanjutnya
  // Simpan posisi terakhir
  for (i = 0; i < 29; i++) {
    PrevGoalPos[i] = wGoalPos[i];
  }
}