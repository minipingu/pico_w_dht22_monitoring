# Monitoring Suhu & Kelembaban DHT22 — Raspberry Pi Pico W (Traffic Light RYG, Wokwi, ThingSpeak & Telegram)

Proyek IoT pemantau suhu dan kelembaban berbasis **Raspberry Pi Pico W (MicroPython)** dengan indikator **Traffic Light LED RYG (Red - Yellow - Green)** yang dapat langsung dijalankan di **Wokwi Simulator** maupun diunggah ke perangkat **Raspberry Pi Pico W fisik** untuk berjalan secara *standalone* otomatis tanpa Thonny.

## Daftar Isi

- [Daftar Fitur](#daftar-fitur)
- [Standar Ambang Batas Suhu & Kelembaban](#standar-ambang-batas-suhu--kelembaban)
- [1. Struktur Berkas Proyek](#1-struktur-berkas-proyek)
- [2. Gambar & Tabel Skema Wiring](#2-gambar--tabel-skema-wiring)
  - [Tabel Koneksi Pinout Lengkap](#tabel-koneksi-pinout-lengkap)
  - [Catatan Penting Rangkaian Fisik vs Wokwi](#catatan-penting-rangkaian-fisik-vs-wokwi)
- [3. Cara Menjalankan di Wokwi Simulator](#3-cara-menjalankan-di-wokwi-simulator)
  - [Opsi A: Melalui Wokwi Web (`wokwi.com`)](#opsi-a-melalui-wokwi-web-wokwicom)
  - [Opsi B: Melalui VS Code (Ekstensi Wokwi Simulator)](#opsi-b-melalui-vs-code-ekstensi-wokwi-simulator)
  - [Cara Menguji Kondisi Normal, Warning, dan Bahaya di Wokwi](#cara-menguji-kondisi-normal-warning-dan-bahaya-di-wokwi)
- [4. Cara Menghubungkan ke ThingSpeak & Membuat Widget Bawaan (Tanpa HTML)](#4-cara-menghubungkan-ke-thingspeak--membuat-widget-bawaan-tanpa-html)
  - [A. Membuat Channel & Mengambil Write API Key](#a-membuat-channel--mengambil-write-api-key)
  - [B. Tata Cara Pembuatan Widget Bawaan ThingSpeak (Tanpa HTML)](#b-tata-cara-pembuatan-widget-bawaan-thingspeak-tanpa-html)
    - [1. Merapikan Grafik Bawaan (`Field 1 Chart` & `Field 2 Chart`)](#1-merapikan-grafik-bawaan-field-1-chart--field-2-chart)
    - [2. Membuat Widget `Gauge` (Jarum Pengukur Suhu & Kelembaban)](#2-membuat-widget-gauge-jarum-pengukur-suhu--kelembaban)
    - [3. Membuat Widget `Numeric Display` (Tampilan Angka Digital)](#3-membuat-widget-numeric-display-tampilan-angka-digital)
    - [4. Membuat Widget `Lamp Indicator` (Lampu Peringatan Traffic Light)](#4-membuat-widget-lamp-indicator-lampu-peringatan-traffic-light)
- [5. Cara Mengaktifkan Peringatan ke Telegram](#5-cara-mengaktifkan-peringatan-ke-telegram)
  - [Langkah 1: Membuat Bot Telegram & Mendapatkan Token](#langkah-1-membuat-bot-telegram--mendapatkan-token)
  - [Langkah 2: Mengaktifkan Bot & Mendapatkan Chat ID](#langkah-2-mengaktifkan-bot--mendapatkan-chat-id)
  - [Langkah 3: Memasukkan Konfigurasi ke `main.py`](#langkah-3-memasukkan-konfigurasi-ke-mainpy)
  - [Contoh Pesan Peringatan yang Masuk ke Telegram](#contoh-pesan-peringatan-yang-masuk-ke-telegram)
  - [Menggunakan 1 Telegram untuk 2 Device (atau Lebih)](#menggunakan-1-telegram-untuk-2-device-atau-lebih)
- [6. Cara Memasang ke Raspberry Pi Pico W Fisik agar Running Standalone Otomatis](#6-cara-memasang-ke-raspberry-pi-pico-w-fisik-agar-running-standalone-otomatis)
  - [Tahap 1: Pasang Firmware MicroPython di Pico W (Jika Belum Pernah)](#tahap-1-pasang-firmware-micropython-di-pico-w-jika-belum-pernah)
  - [Tahap 2: Sesuaikan Konfigurasi Perangkat & Wi-Fi di `main.py`](#tahap-2-sesuaikan-konfigurasi-perangkat--wi-fi-di-mainpy)
  - [Tahap 3: Simpan sebagai `main.py` di Memori Flash Pico W](#tahap-3-simpan-sebagai-mainpy-di-memori-flash-pico-w)
    - [Cara A: Menggunakan Thonny IDE (Paling Mudah)](#cara-a-menggunakan-thonny-ide-paling-mudah)
    - [Cara B: Menggunakan Terminal (`mpremote`)](#cara-b-menggunakan-terminal-mpremote)
  - [Tahap 4: Uji Running Standalone Otomatis Tanpa Thonny / Laptop](#tahap-4-uji-running-standalone-otomatis-tanpa-thonny--laptop)

## Daftar Fitur

- **Pembacaan Sensor DHT22 (`GP16`)** secara real-time setiap 2 detik (suhu dalam °C dan kelembaban dalam %).
- **Indikator Traffic Light LED RYG (3 Level Kondisi):**
  - **LED Hijau (`GP14`) — `NORMAL`:** Suhu `<= 27.0 °C` **dan** Kelembaban ideal `40% – 60%`.
  - **LED Kuning (`GP12`) — `WARNING`:** Suhu `27.1 – 30.0 °C` **atau** Kelembaban `30% – 39.9%` (agak kering) / `60.1% – 70%` (agak lembab).
  - **LED Merah (`GP13`) — `BAHAYA`:** Suhu `> 30.0 °C` **atau** Kelembaban `< 30%` (terlalu kering) / `> 70%` (terlalu lembab).
- **Alarm Buzzer (`GP15`):** Berbunyi nada peringatan putus-putus selama **3 detik** saat status baru memasuki kondisi **BAHAYA** (LED Merah), lalu otomatis diam agar tidak mengganggu sementara LED Merah & LCD tetap siaga, serta mencetak status lengkap pada Serial Monitor.
- **Tampilan LCD 16x2 I2C (`GP20`/`GP21`):**
  - **Baris 1 (Atas):** Menampilkan status Traffic Light beserta nilai suhu & kelembaban terkini:
    - Hijau: `NORMAL 25°C 60%`
    - Kuning: `WARNING 28°C 60%`
    - Merah: `BAHAYA 31°C 75%`
  - **Baris 2 (Bawah):** Menampilkan *running text* (teks berjalan) terus-menerus: `Created by Antigravity with Support by Atem Andakara` — tetap berjalan halus secara *standalone* (tanpa harus di-run di Thonny, dengan koneksi Wi-Fi *non-blocking*).
- **Koneksi Wi-Fi Terkonfigurasi & Non-Blocking:** Mudah diubah di bagian atas `main.py` (`Wokwi-GUEST` untuk simulasi atau Wi-Fi 2.4 GHz untuk Pico W fisik), tanpa membekukan tampilan LCD saat router belum terhubung.
- **Integrasi ThingSpeak:** Mengirim data suhu, kelembaban, level status Traffic Light (`0=NORMAL`, `1=WARNING`, `2=BAHAYA`) ke nomor field yang dapat disesuaikan per perangkat (`Device-1`: `field1–field3`, `Device-2`: `field4–field6`) beserta parameter `status=DEVICE_NAME` setiap 20 detik, siap dipantau lewat widget bawaan ThingSpeak.
- **Notifikasi Telegram Bot:** Mengirim pesan peringatan otomatis ke Telegram saat status **BAHAYA** lengkap dengan penyebabnya (beserta jeda anti-spam 60 detik, pesan pemulihan saat kembali ke `NORMAL` / `WARNING`, dan identitas `DEVICE_NAME` untuk multi-perangkat).
- **Mandiri Tanpa Library Tambahan:** Driver LCD 16x2 I2C sudah tertanam langsung di dalam [main.py](main.py), cukup 1 file kode saja.

---

## Standar Ambang Batas Suhu & Kelembaban

Penentuan standar kelembaban mengikuti pedoman kualitas udara dalam ruang **Permenkes RI No. 1077/2011** dan standar **ASHRAE** (kelembaban relatif ideal **40% – 60% RH** untuk kesehatan ruangan maupun keamanan perangkat elektronik):

| Level / Lampu | Kondisi Suhu (°C) | Kondisi Kelembaban (% RH) | Tampilan Baris 1 LCD | Buzzer & Telegram |
| :--- | :--- | :--- | :--- | :--- |
| **Hijau (`NORMAL`)** | `<= 27.0 °C` | `40% – 60%` *(keduanya harus terpenuhi)* | `NORMAL XX°C xx%` | Mati / Diam |
| **Kuning (`WARNING`)** | `27.1 – 30.0 °C` | `30% – 39.9%` *(agak kering)* atau `60.1% – 70%` *(agak lembab)* | `WARNING XX°C xx%` | Diam *(indikator visual)* |
| **Merah (`BAHAYA`)** | `> 30.0 °C` | `< 30%` *(terlalu kering / risiko statis)* atau `> 70%` *(terlalu lembab / risiko jamur & kondensasi)* | `BAHAYA XX°C xx%` | Buzzer 3 detik + Telegram |

> **Aturan Prioritas:** Jika salah satu parameter (suhu **atau** kelembaban) masuk kategori lebih tinggi, status otomatis mengikuti kondisi terberat (misalnya suhu `25 °C` tetapi kelembaban `75%`, maka lampu **Merah / BAHAYA** langsung aktif).

---

## 1. Struktur Berkas Proyek

- [diagram.json](diagram.json) — Skema rangkaian komponen untuk simulator Wokwi (`board-pi-pico-w`) dengan 3 LED Traffic Light RYG.
- [main.py](main.py) — Program utama MicroPython (berjalan otomatis secara *standalone* di Pico W saat dinyalakan).
- [wokwi.toml](wokwi.toml) — Konfigurasi Wokwi untuk VS Code (menunjuk ke `firmware.uf2` & port `rfc2217`).
- [firmware.uf2](firmware.uf2) — Firmware resmi MicroPython v1.29.0 untuk Raspberry Pi Pico W.
- [wiring_diagram.png](wiring_diagram.png) — Gambar skema wiring lengkap.
- [README.md](README.md) — Dokumentasi panduan lengkap proyek.

---

## 2. Gambar & Tabel Skema Wiring

![Skema Wiring DHT22 Raspberry Pi Pico W](wiring_diagram.png)

### Tabel Koneksi Pinout Lengkap

| Komponen | Pin Komponen | Pin Fisik Pico W | Pin GPIO Pico W | Warna Kabel | Keterangan |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **DHT22** | `VCC` | **Pin 36** | `3V3 (OUT)` | Merah / Pink | Catu daya aman 3.3V untuk logika RP2040 |
| **DHT22** | `SDA` (Data) | **Pin 21** | `GP16` | Hijau | Jalur data sensor |
| **DHT22** | `NC` | - | - | - | Tidak disambung |
| **DHT22** | `GND` | **Pin 23** | `GND.5` | Hitam / Abu | Jalur ground sensor |
| **Resistor R4 (10 kΩ)** | Kaki 1 & Kaki 2 | Pin 21 ↔ Pin 36 | `GP16` ↔ `3V3` | Hijau / Merah | Resistor pull-up antara `SDA` dan `VCC` DHT22 |
| **LCD 16x2 I2C** | `VCC` | **Pin 40** | `VBUS (5V)` | Merah | Daya 5V dari USB agar kontras & backlight cerah |
| **LCD 16x2 I2C** | `GND` | **Pin 38** | `GND.8` | Hitam / Abu | Jalur ground LCD |
| **LCD 16x2 I2C** | `SDA` | **Pin 26** | `GP20` | Biru | Jalur Data `I2C0 SDA` |
| **LCD 16x2 I2C** | `SCL` | **Pin 27** | `GP21` | Kuning / Emas | Jalur Clock `I2C0 SCL` |
| **LED Merah (R)** + **R1 (220 Ω)** | `A` (+ Anoda) | **Pin 17** | `GP13` | Merah | Menyala saat status **BAHAYA** |
| **LED Merah (R)** | `C` (- Katoda) | **Pin 18** | `GND.4` | Hitam / Abu | Ground LED Merah |
| **LED Kuning (Y)** + **R2 (220 Ω)** | `A` (+ Anoda) | **Pin 16** | `GP12` | Kuning / Emas | Menyala saat status **WARNING** |
| **LED Kuning (Y)** | `C` (- Katoda) | **Pin 18** | `GND.4` | Hitam / Abu | Ground LED Kuning |
| **LED Hijau (G)** + **R3 (220 Ω)** | `A` (+ Anoda) | **Pin 19** | `GP14` | Hijau | Menyala saat status **NORMAL** |
| **LED Hijau (G)** | `C` (- Katoda) | **Pin 18** | `GND.4` | Hitam / Abu | Ground LED Hijau |
| **Buzzer Piezo** | `Pin 2` (+ / Merah) | **Pin 20** | `GP15` | Oranye | Sinyal PWM alarm (`2400 Hz`) saat status **BAHAYA** |
| **Buzzer Piezo** | `Pin 1` (- / Hitam) | **Pin 18** | `GND.4` | Hitam / Abu | Ground Buzzer |

### Catatan Penting Rangkaian Fisik vs Wokwi

1. **Modul Traffic Light LED RYG Fisik (4 Pin) vs 3 LED Diskrit:**
   - Pada hardware fisik, jika Anda memakai **Modul Traffic Light LED RYG siap pakai** (biasanya memiliki 4 pin header: `GND`, `R`, `Y`, `G`), modul tersebut **sudah memiliki resistor bawaan** pada PCB-nya. Cukup sambungkan langsung:
     - `R` (Merah) → **Pin 17 (`GP13`)**
     - `Y` (Kuning) → **Pin 16 (`GP12`)**
     - `G` (Hijau) → **Pin 19 (`GP14`)**
     - `GND` → **Pin 18 (`GND.4`)**
   - Jika memakai **3 LED terpisah** (atau di simulator Wokwi yang memakai 3 `wokwi-led`), pasang masing-masing resistor **220 Ω** seri di kaki Anoda (`+`).
2. **Resistor Pull-Up DHT22 (`10 kΩ`):**
   - Jika memakai **DHT22 tipe 4 kaki (polos)** seperti di Wokwi, pasang resistor **4.7 kΩ – 10 kΩ** antara pin `SDA` dan `3V3`.
   - Jika memakai **modul DHT22 tipe 3 kaki (sudah terpasang di PCB kecil)**, resistor pull-up biasanya sudah ada di modulnya sehingga bisa langsung dihubungkan `VCC -> 3V3`, `DATA -> GP16`, `GND -> GND`.
3. **Polaritas Buzzer:**
   - Pada komponen `wokwi-buzzer`, **Pin 1 adalah Negatif (GND)** dan **Pin 2 adalah Positif (Signal PWM)**. Jangan terbalik agar suara muncul di simulasi.
   - Jika di perangkat keras fisik Anda memakai **Buzzer Aktif DC** (bukan buzzer pasif piezo), ubah `BUZZER_PASSIVE = False` di bagian konfigurasi `main.py`.
4. **Alamat I2C LCD 16x2:**
   - Program otomatis memindai alamat I2C (`0x27` maupun `0x3F`). Jika layar LCD fisik menyala tetapi teks belum terlihat, putar trimpot biru (potensiometer kontras) di belakang modul I2C LCD menggunakan obeng kecil.
   - Untuk pemakaian hardware fisik jangka panjang dengan LCD 5V, disarankan menambahkan *Logic Level Shifter* 3.3V–5V di jalur `SDA` dan `SCL` agar pin RP2040 lebih aman.

---

## 3. Cara Menjalankan di Wokwi Simulator

### Opsi A: Melalui Wokwi Web (`wokwi.com`)

1. Buka situs Wokwi dan buat proyek baru dengan board **Raspberry Pi Pico W** (pilih template **MicroPython**).
2. Buka tab **`diagram.json`**, hapus isinya lalu salin seluruh isi file [diagram.json](diagram.json).
3. Buka tab **`main.py`**, hapus isinya lalu salin seluruh isi file [main.py](main.py).
4. Pastikan pengaturan Wi-Fi di `main.py` tetap memakai:
   ```python
   WIFI_SSID = "Wokwi-GUEST"
   WIFI_PASSWORD = ""
   ```
5. Isi `DEVICE_NAME`, `THINGSPEAK_API_KEY`, `TELEGRAM_BOT_TOKEN`, dan `TELEGRAM_CHAT_ID` (lihat Bagian 4 dan Bagian 5 di bawah).
6. Klik tombol **Play (Start Simulation)**.

### Opsi B: Melalui VS Code (Ekstensi Wokwi Simulator)

1. Buka folder `pico_w_dht22_monitoring` di **VS Code** (`File` -> `Open Folder...`).
2. Pastikan ekstensi **Wokwi Simulator** (`wokwi.wokwi-vscode`) sudah terpasang dan aktif.
3. Buka tab [diagram.json](diagram.json), lalu klik tombol hijau **Play (Start Simulation)** di kanan atas kanvas (biarkan tab simulator tetap terlihat di layar, misalnya gunakan *Split Editor Right*).
4. Buka terminal **PowerShell** baru di VS Code (bukan tab *Wokwi Terminal* `>>>`), lalu salin `main.py` ke flash simulator:
   ```powershell
   py -m mpremote connect port:rfc2217://localhost:4000 fs cp main.py :main.py
   ```
5. Klik tombol **Restart Simulation** pada kanvas Wokwi (atau tekan `Ctrl+D` di *Wokwi Terminal*). Program akan langsung berjalan otomatis.

### Cara Menguji Kondisi Normal, Warning, dan Bahaya di Wokwi

1. Saat simulasi baru dimulai, nilai default DHT22 adalah **25 °C** dan **60 %** (**NORMAL**):
   - **LED Hijau** menyala, **LED Kuning**, **LED Merah**, dan **Buzzer** mati.
   - LCD baris 1 menampilkan `NORMAL 25°C 60%`.
   - LCD baris 2 terus menggulir *running text*: `Created by Antigravity with Support by Atem Andakara`.
2. Klik komponen **DHT22** pada kanvas simulasi, lalu geser slider suhu ke **28 °C** (atau kelembaban ke **65 %** / **35 %**):
   - **LED Kuning** langsung menyala (`WARNING`), LED Hijau & Merah mati, buzzer tetap diam.
   - LCD baris 1 menampilkan `WARNING 28°C 60%` (atau sesuai nilai suhu/kelembaban aktual), sementara baris 2 tetap menggulir *running text*.
3. Geser slider suhu ke atas **30 °C** (misalnya **32 °C**) atau kelembaban ke `< 30%` / `> 70%` (misalnya **80 %**):
   - **LED Merah** langsung menyala (`BAHAYA`).
   - **Buzzer** berbunyi alarm putus-putus selama sekitar **3 detik** lalu berhenti otomatis agar tidak bising terus-menerus (bisa berbunyi lagi jika status sempat turun ke Warning/Normal lalu masuk Bahaya lagi).
   - LCD baris 1 menampilkan `BAHAYA 32°C 60%` (atau sesuai nilai aktual), baris 2 tetap menggulir *running text*.
   - Serial Monitor mencetak `[BAHAYA] Suhu: ... | Lembab: ... | <penyebab>`.
   - Notifikasi peringatan langsung terkirim ke Telegram dan status `2` tercatat di ThingSpeak.
4. Turunkan kembali suhu ke `<= 27 °C` & kelembaban `40–60 %` → alarm berhenti otomatis, LED Hijau menyala kembali, LCD menampilkan `NORMAL XX°C xx%`, dan pesan pemulihan terkirim ke Telegram.

---

## 4. Cara Menghubungkan ke ThingSpeak & Membuat Widget Bawaan (Tanpa HTML)

### A. Membuat Channel & Mengambil Write API Key

1. Buka situs `https://thingspeak.com` lalu **Sign In** (atau buat akun gratis menggunakan akun MathWorks).
2. Klik menu **Channels** -> **My Channels** -> klik tombol **New Channel**.
3. Isi konfigurasi channel (nama field disesuaikan dengan `DEVICE_NAME`, tanpa perlu keterangan satuan):
   - **Name:** `Monitoring Suhu & Kelembaban`
   - Centang **Field 1**, isi nama: `Suhu Device-1`
   - Centang **Field 2**, isi nama: `Kelembaban Device-1`
   - Centang **Field 3**, isi nama: `Status Device-1`
   - *(Opsional jika menggabungkan 2 perangkat dalam 1 Channel ThingSpeak yang sama):*
     - Centang **Field 4**, isi nama: `Suhu Device-2`
     - Centang **Field 5**, isi nama: `Kelembaban Device-2`
     - Centang **Field 6**, isi nama: `Status Device-2`
   - Centang **Show Status** agar parameter `status` (berisi `DEVICE_NAME`) ikut terlihat pada tampilan channel.
4. Gulir ke bawah lalu klik **Save Channel**.
5. Buka tab **API Keys** pada halaman channel Anda, lalu salin kode di bagian **Write API Key**.
6. Buka file [main.py](main.py) dan sesuaikan Write API Key serta nomor field untuk masing-masing device:
   ```python
   # Contoh untuk Device-1
   DEVICE_NAME = "Device-1"
   THINGSPEAK_API_KEY = "MASUKKAN_WRITE_API_KEY_ANDA"
   THINGSPEAK_FIELD_SUHU = 1
   THINGSPEAK_FIELD_KELEMBABAN = 2
   THINGSPEAK_FIELD_STATUS = 3
   ```
   *(Untuk **Device-2** jika memakai 1 Channel yang sama, ubah `DEVICE_NAME = "Device-2"` serta set field menjadi `4`, `5`, dan `6`. Karena akun gratis ThingSpeak memiliki batas minimal jeda **15 detik** per channel, jika 2 device memakai 1 Write API Key yang sama, naikkan `THINGSPEAK_INTERVAL_MS` menjadi `35000` atau gunakan 2 Channel terpisah agar tidak terkena rate limit).*
7. Jalankan simulasi atau Pico W Anda. Data otomatis masuk ke ThingSpeak lengkap dengan parameter `status=DEVICE_NAME`.

### B. Tata Cara Pembuatan Widget Bawaan ThingSpeak (Tanpa HTML)

Semua tampilan di bawah menggunakan **Widget resmi bawaan ThingSpeak** yang ada pada tab **Private View** (atau **Public View**) tanpa perlu menulis kode HTML maupun custom plugin apa pun.

#### 1. Merapikan Grafik Bawaan (`Field 1 Chart` & `Field 2 Chart`)
Grafik garis suhu dan kelembaban muncul otomatis begitu field diaktifkan:
1. Pada tab **Private View**, klik ikon pensil (**Chart Options**) di pojok kanan atas grafik **Field 1**.
2. Atur **Title** menjadi `Grafik Suhu Device-1` dan **Y-Axis Label** menjadi `Suhu Device-1`.
3. Atur **Results** (misalnya `60`) agar grafik fokus pada data terbaru, lalu klik **Save**.
4. Ulangi langkah yang sama untuk grafik **Field 2** dengan **Title** `Grafik Kelembaban Device-1` dan **Y-Axis Label** `Kelembaban Device-1`.
5. *(Jika ada Device-2 di channel yang sama, rapikan juga **Field 4** untuk `Grafik Suhu Device-2` dan **Field 5** untuk `Grafik Kelembaban Device-2`).*

#### 2. Membuat Widget `Gauge` (Jarum Pengukur Suhu & Kelembaban)
1. Pada halaman **Private View**, klik tombol **Add Widgets** di bagian atas.
2. Pilih **Gauge** -> klik **Next**.
3. Isi pengaturan **Gauge Suhu Device-1**:
   - **Name:** `Gauge Suhu Device-1`
   - **Field:** `Field 1` *(atau `Field 4` untuk Device-2)*
   - **Min:** `0` | **Max:** `50`
   - Centang **Display Value**
   - **Update Interval:** `15` (detik)
   - Pada bagian **Range** (zona warna), klik **Add Range**:
     - Zona Normal: `0` sampai `27` -> Warna **Green** (Hijau)
     - Zona Warning: `27` sampai `30` -> Warna **Yellow** (Kuning)
     - Zona Bahaya: `30` sampai `50` -> Warna **Red** (Merah)
4. Klik **Create**.
5. Ulangi klik **Add Widgets** -> **Gauge** untuk membuat **Gauge Kelembaban Device-1**:
   - **Name:** `Gauge Kelembaban Device-1`
   - **Field:** `Field 2` *(atau `Field 5` untuk Device-2)*
   - **Min:** `0` | **Max:** `100`
   - Centang **Display Value**, **Update Interval:** `15`.
   - Zona warna (**Add Range**):
     - Terlalu Kering (Bahaya): `0` sampai `30` -> **Red** (Merah)
     - Agak Kering (Warning): `30` sampai `40` -> **Yellow** (Kuning)
     - Ideal (Normal): `40` sampai `60` -> **Green** (Hijau)
     - Agak Lembab (Warning): `60` sampai `70` -> **Yellow** (Kuning)
     - Terlalu Lembab (Bahaya): `70` sampai `100` -> **Red** (Merah)
   - Klik **Create**.

#### 3. Membuat Widget `Numeric Display` (Tampilan Angka Digital)
1. Klik **Add Widgets** -> pilih **Numeric Display** -> klik **Next**.
2. Isi pengaturan:
   - **Name:** `Suhu Device-1`
   - **Field:** `Field 1` *(atau `Field 4` untuk Device-2)*
   - **Update Interval:** `15`
   - **Data Type:** `Decimal` dengan `1 decimal place`
3. Klik **Create**.
4. Buat satu lagi **Numeric Display** untuk `Kelembaban Device-1` menggunakan **Field 2** *(atau `Field 5` untuk Device-2)*.

#### 4. Membuat Widget `Lamp Indicator` (Lampu Peringatan Traffic Light)
1. Klik **Add Widgets** -> pilih **Lamp Indicator** -> klik **Next**.
2. Isi pengaturan untuk indikator **BAHAYA (Merah)**:
   - **Name:** `Lampu Bahaya Device-1`
   - **Condition:** pilih **Field 3** *(atau **Field 6** untuk Device-2)* -> **is greater than** -> isi **`1`** *(bernilai `2` saat Bahaya)*
   - **Update Interval:** `15`
   - **Color:** pilih **Red** (Merah)
3. Klik **Create**.
4. *(Opsional)* Buat satu lagi **Lamp Indicator** untuk indikator **WARNING (Kuning)** dengan **Name:** `Lampu Warning Device-1`, **Field 3** -> **is equal to** -> **`1`** dan warna **Yellow**.

---

## 5. Cara Mengaktifkan Peringatan ke Telegram

### Langkah 1: Membuat Bot Telegram & Mendapatkan Token
1. Buka aplikasi **Telegram**, cari akun resmi **`@BotFather`** (bertanda centang biru).
2. Tekan **Start**, lalu kirim perintah:
   ```text
   /newbot
   ```
3. Ketik nama tampilan bot (contoh: `Monitor Suhu Ruangan`).
4. Ketik username bot yang harus berakhiran `bot` (contoh: `pico_suhu_rumah_bot`).
5. `@BotFather` akan membalas dengan **HTTP API Token** (contoh format: `7123456789:AAHxxxxxxxxxxxxxxxxxxxxxxxxxxxx`). Simpan token ini.

### Langkah 2: Mengaktifkan Bot & Mendapatkan Chat ID
1. Buka link bot baru Anda dari pesan `@BotFather`, lalu tekan tombol **START** (atau kirim pesan `/start`). **Langkah ini wajib** karena bot Telegram tidak boleh mengirim pesan pertama ke user yang belum pernah menekan Start.
2. Cari akun **`@userinfobot`** di Telegram -> tekan **Start** -> salin angka pada baris **`Id`** (contoh: `123456789`).
   *(Alternatif tanpa bot pihak ketiga: buka URL `https://api.telegram.org/bot<TOKEN_ANDA>/getUpdates` di browser setelah mengirim chat ke bot Anda, lalu cari nilai `"chat":{"id": 123456789}`).*
   *(Jika ingin dikirim ke Grup Telegram: masukkan bot ke dalam grup, kirim 1 pesan di grup, lalu cek `getUpdates` — ID grup biasanya diawali tanda minus seperti `-1001234567890`).*

### Langkah 3: Memasukkan Konfigurasi ke `main.py`
Buka [main.py](main.py) dan ubah bagian pengaturan Telegram:
```python
TELEGRAM_ENABLED = True
TELEGRAM_BOT_TOKEN = "7123456789:AAHxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
TELEGRAM_CHAT_ID = "123456789"
TELEGRAM_COOLDOWN_MS = 60000
TELEGRAM_SEND_RECOVERY = True
```

### Contoh Pesan Peringatan yang Masuk ke Telegram
Saat kondisi memasuki **BAHAYA** (suhu `> 30 °C` atau kelembaban `< 30%` / `> 70%`):
```text
[Device-1] BAHAYA! Kondisi Lingkungan Melebihi Batas
Perangkat     : Device-1
Suhu saat ini : 31.5 C (Normal <= 27.0 C)
Kelembaban    : 74.0 % (Ideal 40-60 %)
Penyebab      : Suhu > 30.0C, Lembab > 70% (Basah)
Status        : LED MERAH (BAHAYA) & Alarm AKTIF
```
Saat kondisi turun kembali menjadi **NORMAL** (atau **WARNING**):
```text
[Device-1] INFO: Kondisi Kembali NORMAL
Perangkat     : Device-1
Suhu saat ini : 25.8 C
Kelembaban    : 56.0 %
Keterangan    : Suhu & Kelembaban Ideal
Status        : LED HIJAU (NORMAL) AKTIF
```

### Menggunakan 1 Telegram untuk 2 Device (atau Lebih)
Bisa. Beberapa Raspberry Pi Pico W dapat mengirim notifikasi ke **1 Bot Telegram & 1 Chat ID yang sama** secara bersamaan tanpa bentrok (karena semua perangkat hanya memanggil API kirim pesan `sendMessage`).

Pengaturan di masing-masing Pico W:

| Pengaturan di `main.py` | Pico W #1 | Pico W #2 | Keterangan |
| :--- | :--- | :--- | :--- |
| `DEVICE_NAME` | `"Device-1"` | `"Device-2"` | Nama perangkat (*device name*) **dibedakan** untuk Telegram & parameter `status` ThingSpeak |
| `TELEGRAM_BOT_TOKEN` | Token Bot Anda | Token Bot **yang sama** | Sama persis |
| `TELEGRAM_CHAT_ID` | Chat ID Anda | Chat ID **yang sama** | Sama persis |
| `THINGSPEAK_API_KEY` | Write Key Channel Anda | Write Key **yang sama** *(1 Channel)* atau **Channel 2** | Jika pakai **1 Channel sama**, atur field terpisah (`1,2,3` & `4,5,6`) dan jeda `THINGSPEAK_INTERVAL_MS >= 35000`; jika pakai **2 Channel terpisah**, masing-masing tetap memakai field `1,2,3` |
| `THINGSPEAK_FIELD_SUHU / KELEMBABAN / STATUS` | `1, 2, 3` | `4, 5, 6` *(1 Channel)* / `1, 2, 3` *(2 Channel)* | Menyesuaikan nomor field ThingSpeak dengan masing-masing perangkat |

---

## 6. Cara Memasang ke Raspberry Pi Pico W Fisik agar Running Standalone Otomatis

Di lingkungan MicroPython, Raspberry Pi Pico W memiliki aturan booting bawaan: setiap kali mendapatkan daya listrik, Pico W otomatis mencari dan mengeksekusi file bernama **`main.py`** di direktori utama (*root* `/`) memori flash internalnya — **tanpa perlu tersambung ke komputer ataupun menjalankan klik Run di Thonny**.

Program pada [main.py](main.py) juga sudah dirancang agar **running text LCD tetap berjalan mulus secara standalone**:
- Ada jeda stabilisasi daya awal (`300 ms`) & *auto-retry* inisialisasi I2C LCD saat menyala dari charger/powerbank.
- Koneksi ulang Wi-Fi di dalam loop bersifat **non-blocking**, sehingga apabila perangkat dipakai di lokasi tanpa Wi-Fi (atau `WIFI_SSID` belum diubah), teks berjalan baris 2 tidak pernah macet/membeku.
- Dilengkapi pengaman *top-level* untuk pemulihan otomatis apabila terjadi gangguan sesaat.

### Tahap 1: Pasang Firmware MicroPython di Pico W (Jika Belum Pernah)
1. Tahan tombol putih **BOOTSEL** pada papan Raspberry Pi Pico W.
2. Sambil terus menahan **BOOTSEL**, colokkan kabel **Micro-USB** (kabel data, bukan kabel charger saja) ke komputer/laptop, lalu lepaskan tombol **BOOTSEL**.
3. Di File Explorer Windows akan muncul drive baru bernama **`RPI-RP2`**.
4. Salin file [firmware.uf2](firmware.uf2) ke dalam drive **`RPI-RP2`**.
5. Drive `RPI-RP2` akan tertutup otomatis dan Pico W melakukan restart dengan MicroPython aktif.

### Tahap 2: Sesuaikan Konfigurasi Perangkat & Wi-Fi di `main.py`
Sebelum diunggah ke Pico W fisik, sesuaikan `DEVICE_NAME` (terutama jika memasang 2 device dengan 1 Telegram), serta ganti `WIFI_SSID` dan `WIFI_PASSWORD` dari `Wokwi-GUEST` ke jaringan Wi-Fi asli Anda (catatan: Pico W mendukung Wi-Fi **2.4 GHz**, bukan 5 GHz; jika ingin murni offline tanpa Wi-Fi, boleh isi `WIFI_SSID = ""`):
```python
DEVICE_NAME = "Device-1 (Ruang A)"  # Bedakan nama untuk setiap Pico W
WIFI_SSID = "Nama_WiFi_2.4GHz_Anda"
WIFI_PASSWORD = "Password_WiFi_Anda"
```

### Tahap 3: Simpan sebagai `main.py` di Memori Flash Pico W

Pilih salah satu cara berikut:

#### Cara A: Menggunakan Thonny IDE (Paling Mudah)
1. Buka aplikasi **Thonny** -> menu **Run** -> **Configure interpreter...** -> pilih **MicroPython (Raspberry Pi Pico)** dan port COM yang sesuai -> klik **OK**.
2. Buka file [main.py](main.py) di Thonny.
3. Pilih menu **File** -> **Save as...** -> pilih **Raspberry Pi Pico**.
4. Ketik nama file tepat: **`main.py`** (huruf kecil semua, berada di folder utama `/`), lalu klik **OK**.

#### Cara B: Menggunakan Terminal (`mpremote`)
1. Pastikan Thonny sedang tertutup agar port COM tidak bentrok.
2. Jalankan perintah berikut di PowerShell / Command Prompt dari dalam folder proyek:
   ```powershell
   py -m mpremote fs cp main.py :main.py
   py -m mpremote reset
   ```
   Untuk memeriksa apakah file sudah benar-benar tersimpan di root flash Pico W:
   ```powershell
   py -m mpremote fs ls
   ```
   Pastikan nama `main.py` muncul dalam daftar.

### Tahap 4: Uji Running Standalone Otomatis Tanpa Thonny / Laptop
1. Cabut kabel USB Pico W dari laptop.
2. Colokkan kabel USB Pico W ke **adaptor charger HP 5V**, **powerbank**, atau port USB listrik lainnya.
3. Dalam 1–2 detik setelah mendapat listrik:
   - LED Merah (`GP13`), Kuning (`GP12`), dan Hijau (`GP14`) menyala bergantian singkat disertai bunyi Buzzer singkat sebagai uji wiring awal.
   - LCD 16x2 menyala: baris 2 langsung menjalankan *running text* `Created by Antigravity with Support by Atem Andakara` terus-menerus, dan baris 1 segera menampilkan status (`NORMAL XX°C xx%` / `WARNING XX°C xx%` / `BAHAYA XX°C xx%`) secara otomatis tanpa perlu membuka Thonny.

> **Tips Mengedit Ulang Setelah Auto-Run Aktif:**
> Jika suatu saat Anda menyambungkan kembali Pico W ke laptop dan ingin mengedit `main.py`, buka **Thonny** lalu klik tombol merah **Stop/Restart backend** (atau tekan `Ctrl+C` di Shell) untuk menghentikan loop sementara, edit file, lalu simpan ulang ke Pico.
