import serial
import csv
from datetime import datetime
import msvcrt  # Windows only

# ===== CONFIG =====
PORT = 'COM3'   # ajuste
BAUDRATE = 921600

# ===== ARQUIVO =====
now = datetime.now()
filename = now.strftime("data_%Y-%m-%d_%H-%M-%S.csv")

# ===== SERIAL =====
ser = serial.Serial(PORT, BAUDRATE, timeout=1)

print(f"Conectado à {PORT}")
print(f"Salvando em: {filename}")
print("Pressione ESC para parar...\n")

# ===== CSV =====
with open(filename, mode='w', newline='') as file:
    writer = csv.writer(file)
    writer.writerow(["TIME", "PWM", "CNT", "DGT_f", "VRC", "VRCD_f"])

    try:
        while True:

            # ===== PARAR COM ESC =====
            if msvcrt.kbhit():
                key = msvcrt.getch()
                if key == b'\x1b':  # ESC
                    print("\nAquisição interrompida (ESC).")
                    break

            # ===== LEITURA SERIAL =====
            line = ser.readline()

            if not line:
                continue

            try:
                # Decodificação robusta
                line = line.decode('latin-1').strip()

                data = line.split(',')

                if len(data) != 5:
                    continue

                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

                pwm   = int(data[0])
                CNT   = int(data[1])
                DGT_f = float(data[2])
                VRC   = int(data[3])
                VRCD_f= float(data[4])

                writer.writerow([timestamp, pwm, CNT, DGT_f, VRC, VRCD_f])

            except:
                continue

    except KeyboardInterrupt:
        print("\nInterrompido pelo teclado.")

ser.close()