import serial
import csv
from datetime import datetime
import keyboard

# Caminho da pasta para guardar os arquivos gerados
folder = 'C:/Users/filip/OneDrive - cear.ufpb.br/IC/2.0/H-Bridge - V3/Dados/CSV_Files'

# Nome do arquivo com data e hora atual
now = datetime.now()
file_name = now.strftime('data_%d-%m-%Y_%H-%M-%S.csv')

# Caminho completo pasta + nome do arquivo
path = f'{folder}/{file_name}'

# Configura a porta serial — ajuste conforme necessário
serial_port = serial.Serial('COM4', 921600) 

# Abre o arquivo CSV em modo de acréscimo
with open(path, mode='a', newline='', encoding='utf-8') as csv_file:
    writer = csv.writer(csv_file)
    writer.writerow(['Time', 'PWM_L','PWM_R', 'IS1', 'IS2', 'IS3', 'IS4', 'V1', 'V2'])
    #writer.writerow(['Time', 'PWM','CNT', 'DGT', 'VRC', 'VRCD'])

    print('Gravando dados da serial... Pressione ESC para parar.')
    try:
        while True:
            if keyboard.is_pressed('esc'):
                print('ESC pressionado. Encerrando gravação.')
                break

            if serial_port.in_waiting:
                line = serial_port.readline().decode('utf-8', errors='ignore').strip()
                read = line.split(',')
                
                now = datetime.now()
                time_now = now.strftime('%H:%M:%S') + f'.{int(now.microsecond / 1000):03d}'

                writer.writerow([time_now] + read)
                print([time_now] + read)

    except Exception as e:
        print('Erro durante execução:', e)
    finally:
        serial_port.close()
        print('Porta serial fechada. Arquivo salvo com sucesso.')
