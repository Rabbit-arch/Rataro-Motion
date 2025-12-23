void setup() {
  SerialUSB.begin();
  delay(1000);

  Dxl1.begin(3);                        // 1 Mbps (sesuai default XL-320)
  Dxl1.setPacketType(DXL_PACKET_TYPE2); // xl

  Dxl2.begin(3);                        // 1 Mbps (sesuai default XL-320)
  Dxl2.setPacketType(DXL_PACKET_TYPE1); // ax + mx

  // --- 1. ENABLE TORQUE ---
  for (int i = 0; i < jumlahServo; i++) {
    if (i < 16) {
      Dxl2.jointMode(ID[i]);
      Dxl2.maxTorque(ID[i], 1023);
    } else {
      Dxl1.jointMode(ID[i]);
    }
  }
  delay(100);

  // --- 2. SETUP DATA SOURCE ---
    SET_UJI_FRAME(heh);

  // --- 3. SOFT START ROUTINE (Safe Startup) ---
  // Baca posisi REAL saat ini agar tidak kaget
  SerialUSB.println("Reading Initial Position...");
  for (int i = 0; i < 29; i++) {
    word currentPos = 0;
    if (i < 16) {
      currentPos = Dxl2.readWord(ID[i], 36); // 36 = Present Position (MX/AX)
    } else {
      currentPos = Dxl1.readWord(ID[i], 37); // 37 = Present Position (XL-320)
    }

    // Validasi pembacaan (cegah nilai 0 jika servo mati)
    if (currentPos == 0 || currentPos > 4096)
      currentPos = 2048; // Default to center if error

        PrevGoalPos[i] = heh[0][i];
  }

  // Gerak perlahan ke Frame Pertama (3000 ms)
  SerialUSB.println("Soft Start: Moving to First Frame...");
  word *firstFrame = (word *)Frame_Uji[0];
  MotionPagePlay(firstFrame, 3000, 0);

  SerialUSB.println("Ready to Play Loop!");
}

void loop() {
  for (int i = 0; i < jumlah_pose_uji; i++) {
    // Cast index row ke pointer
    word *currentFrame = (word *)Frame_Uji[i];

    // Baca Durasi dari Kolom ke-30 (Index 29)
    word frameDuration = currentFrame[29];

    // Safety Minimal/Maksimal Speed
    if (frameDuration < 100)
      frameDuration = 100; // Terlalu cepat bahaya
    if (frameDuration > 5000)
      frameDuration = 5000;

    MotionPagePlay(currentFrame, frameDuration, 0);
  }
}
