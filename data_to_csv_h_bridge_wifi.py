import socket
import csv
from datetime import datetime
from pathlib import Path

# ===== CONFIGURAÇÃO =====
ESP_IP    = "10.168.233.56"      # IP do ESP32
PORT      = 5000
TS_US     = 200                 # 5 kHz
N_SAMPLES = 2048                # igual ao firmware
FOLDER    = Path('C:/Users/filip/OneDrive - cear.ufpb.br/IC/2.0/H-Bridge - V4/Dados/CSV_FILES')

FOLDER.mkdir(parents=True, exist_ok=True)
path = FOLDER / datetime.now().strftime("data_%d-%m-%Y_%H-%M-%S.csv")

sock = socket.create_connection((ESP_IP, PORT), timeout=5)
sock.settimeout(1.0)            # permite Ctrl+C responder

print("Conectado. Gravando... Pressione Ctrl+C para parar.")

n_total = 0
buf = b""

try:
    with open(path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["t_bloco_ms", "PWM_L", "PWM_R",
                         "IS1", "IS2", "IS3", "IS4", "V1", "V2"])

        while True:
            try:
                chunk = sock.recv(65536)
            except socket.timeout:
                continue

            if not chunk:
                print("Conexão encerrada pelo ESP32.")
                break

            buf += chunk
            *lines, buf = buf.split(b"\n")   # a última parte pode estar incompleta

            for raw in lines:
                fields = raw.decode("ascii", errors="ignore").strip().split(",")
                if len(fields) != 8:
                    continue

                t_ms = (n_total % N_SAMPLES) * TS_US / 1000.0
                writer.writerow([f"{t_ms:.1f}"] + fields)
                n_total += 1

                if n_total % N_SAMPLES == 0:
                    print(f"{n_total} linhas | PWM_L={fields[0]} PWM_R={fields[1]}")

            f.flush()

except KeyboardInterrupt:
    print("\nInterrompido pelo usuário.")
finally:
    sock.close()
    print(f"{n_total} linhas salvas em {path}")