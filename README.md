# Monitoring Suhu & Kelembaban DHT22 — Raspberry Pi Pico W (Wokwi, ThingSpeak & Telegram)

Proyek IoT pemantau suhu dan kelembaban berbasis **Raspberry Pi Pico W (MicroPython)** yang dapat langsung dijalankan di **Wokwi Simulator** maupun diunggah ke perangkat **Raspberry Pi Pico W fisik**.

## Daftar Fitur

- **Pembacaan Sensor DHT22** secara real-time setiap 2 detik (suhu dalam °C dan kelembaban dalam %).
- **Indikator 2 LED Status:**
  - **LED Hijau (GP14)** menyala saat kondisi suhu **aman** (`<= 27.0 °C`).
  - **LED Merah (GP13)** menyala saat suhu **di atas batas** (`> 27.0 °C`).
- **Alarm Buzzer (GP15):** Berbunyi nada peringatan putus-putus selama **3 detik** saat suhu baru melewati `27.0 °C` (lalu otomatis diam agar tidak mengganggu, sementara LED Merah & LCD tetap siaga) dan mencetak pesan `PERINGATAN! Suhu diatas 27 derajat` pada Serial Monitor.
- **Tampilan LCD 16x2 I2C (GP20/GP21):**
  - Saat aman (`<= 27.0 °C`): Baris 1 menampilkan `Status: AMAN`, Baris 2 menampilkan suhu dan kelembaban (`S:25.0°C K:60.0%`).
  - Saat bahaya (`> 27.0 °C`): Baris 1 menampilkan teks berjalan `PERINGATAN! Suhu diatas 27 derajat`, sementara Baris 2 tetap stabil menampilkan suhu dan kelembaban terkini.
- **Koneksi Wi-Fi Terkonfigurasi:** Mudah diubah di bagian atas `main.py` (`Wokwi-GUEST` untuk simulasi atau Wi-Fi rumah/kantor untuk Pico W fisik).
- **Integrasi ThingSpeak:** Mengirim suhu (`field1`), kelembaban (`field2`), dan status bahaya (`field3`) secara berkala setiap 20 detik, siap dipantau lewat widget bawaan ThingSpeak.
- **Notifikasi Telegram Bot:** Mengirim pesan peringatan otomatis ke Telegram saat suhu melewati `27.0 °C` (beserta jeda anti-spam 60 detik, pesan pemulihan saat suhu kembali aman, dan identitas nama perangkat / *device name* via `DEVICE_NAME` untuk pemakaian 2 device atau lebih dengan 1 bot Telegram).
- **Mandiri Tanpa Library Tambahan:** Driver LCD 16x2 I2C sudah tertanam langsung di dalam [main.py](main.py), cukup 1 file kode saja.

---

## 1. Struktur Berkas Proyek

- [diagram.json](diagram.json) — Skema rangkaian komponen untuk simulator Wokwi (`board-pi-pico-w`).
- [main.py](main.py) — Program utama MicroPython (berjalan otomatis di Pico W saat dinyalakan).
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
| **Resistor R3 (10 kΩ)** | Kaki 1 & Kaki 2 | Pin 21 ↔ Pin 36 | `GP16` ↔ `3V3` | Hijau / Merah | Resistor pull-up antara `SDA` dan `VCC` DHT22 |
| **LCD 16x2 I2C** | `VCC` | **Pin 40** | `VBUS (5V)` | Merah | Daya 5V dari USB agar kontras & backlight cerah |
| **LCD 16x2 I2C** | `GND` | **Pin 38** | `GND.8` | Hitam / Abu | Jalur ground LCD |
| **LCD 16x2 I2C** | `SDA` | **Pin 26** | `GP20` | Biru | Jalur Data `I2C0 SDA` |
| **LCD 16x2 I2C** | `SCL` | **Pin 27** | `GP21` | Kuning / Emas | Jalur Clock `I2C0 SCL` |
| **LED Merah** + **R1 (220 Ω)** | `A` (+ Anoda) | **Pin 17** | `GP13` | Merah | Menyala saat suhu `> 27.0 °C` |
| **LED Merah** | `C` (- Katoda) | **Pin 18** | `GND.4` | Hitam / Abu | Ground LED Merah |
| **LED Hijau** + **R2 (220 Ω)** | `A` (+ Anoda) | **Pin 19** | `GP14` | Hijau | Menyala saat suhu aman (`<= 27.0 °C`) |
| **LED Hijau** | `C` (- Katoda) | **Pin 18** | `GND.4` | Hitam / Abu | Ground LED Hijau |
| **Buzzer Piezo** | `Pin 2` (+ / Merah) | **Pin 20** | `GP15` | Oranye | Sinyal PWM alarm (`2400 Hz`) saat suhu `> 27.0 °C` |
| **Buzzer Piezo** | `Pin 1` (- / Hitam) | **Pin 18** | `GND.4` | Hitam / Abu | Ground Buzzer |

### Catatan Penting Rangkaian Fisik vs Wokwi

1. **Resistor Pull-Up DHT22 (`10 kΩ`):**
   - Jika memakai **DHT22 tipe 4 kaki (polos)** seperti di Wokwi, pasang resistor **4.7 kΩ – 10 kΩ** antara pin `SDA` dan `3V3`.
   - Jika memakai **modul DHT22 tipe 3 kaki (sudah terpasang di PCB kecil)**, resistor pull-up biasanya sudah ada di modulnya sehingga bisa langsung dihubungkan `VCC -> 3V3`, `DATA -> GP16`, `GND -> GND`.
2. **Polaritas Buzzer:**
   - Pada komponen `wokwi-buzzer`, **Pin 1 adalah Negatif (GND)** dan **Pin 2 adalah Positif (Signal PWM)**. Jangan terbalik agar suara muncul di simulasi.
   - Jika di perangkat keras fisik Anda memakai **Buzzer Aktif DC** (bukan buzzer pasif piezo), ubah `BUZZER_PASSIVE = False` di bagian konfigurasi `main.py`.
3. **Alamat I2C LCD 16x2:**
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

### Cara Menguji Kondisi Aman vs Peringatan di Wokwi

1. Saat simulasi baru dimulai, suhu default DHT22 adalah **25 °C** (`<= 27 °C`):
   - **LED Hijau** menyala, **LED Merah** dan **Buzzer** mati.
   - LCD menampilkan `Status: AMAN` di baris 1 dan `S:25.0°C K:60.0%` di baris 2.
2. Klik komponen **DHT22** pada kanvas simulasi, lalu geser slider suhu ke atas **27 °C** (misalnya **30 °C**):
   - **LED Hijau** langsung mati, **LED Merah** menyala.
   - **Buzzer** berbunyi alarm putus-putus selama sekitar **3 detik** lalu berhenti otomatis agar tidak bising terus-menerus (bisa berbunyi lagi jika suhu sempat turun aman lalu naik lagi `> 27 °C`).
   - Baris 1 LCD menampilkan teks berjalan `PERINGATAN! Suhu diatas 27 derajat`, sementara baris 2 menampilkan suhu & kelembaban terbaru.
   - Serial Monitor mencetak `[ALARM] PERINGATAN! Suhu diatas 27 derajat`.
   - Notifikasi peringatan langsung terkirim ke Telegram dan status alarm `1` tercatat di ThingSpeak.
3. Turunkan kembali suhu ke `<= 27 °C` -> alarm berhenti otomatis, LED Hijau menyala kembali, dan pesan pemulihan terkirim ke Telegram.

---

## 4. Cara Menghubungkan ke ThingSpeak & Membuat Widget Bawaan (Tanpa HTML)

### A. Membuat Channel & Mengambil Write API Key

1. Buka situs `https://thingspeak.com` lalu **Sign In** (atau buat akun gratis menggunakan akun MathWorks).
2. Klik menu **Channels** -> **My Channels** -> klik tombol **New Channel**.
3. Isi konfigurasi channel berikut:
   - **Name:** `Monitoring Suhu & Kelembaban Pico W`
   - Centang **Field 1**, isi nama: `Suhu (C)`
   - Centang **Field 2**, isi nama: `Kelembaban (%)`
   - Centang **Field 3**, isi nama: `Status Peringatan (0=Aman, 1=Panas)`
4. Gulir ke bawah lalu klik **Save Channel**.
5. Buka tab **API Keys** pada halaman channel Anda, lalu salin kode di bagian **Write API Key**.
6. Buka file [main.py](main.py) dan masukkan kode tersebut pada baris berikut:
   ```python
   THINGSPEAK_API_KEY = "MASUKKAN_WRITE_API_KEY_ANDA"
   ```
7. Jalankan simulasi atau Pico W Anda. Data otomatis masuk ke ThingSpeak setiap **20 detik** (batas minimum akun gratis ThingSpeak adalah 15 detik per pengiriman).

### B. Tata Cara Pembuatan Widget Bawaan ThingSpeak (Tanpa HTML)

Semua tampilan di bawah menggunakan **Widget resmi bawaan ThingSpeak** yang ada pada tab **Private View** (atau **Public View**) tanpa perlu menulis kode HTML maupun custom plugin apa pun.

#### 1. Merapikan Grafik Bawaan (`Field 1 Chart` & `Field 2 Chart`)
Grafik garis suhu dan kelembaban muncul otomatis begitu field diaktifkan:
1. Pada tab **Private View**, klik ikon pensil (**Chart Options**) di pojok kanan atas grafik **Field 1**.
2. Atur **Title** menjadi `Grafik Suhu Ruangan (°C)` dan **Y-Axis Label** menjadi `Suhu (°C)`.
3. Atur **Results** (misalnya `60`) agar grafik fokus pada data terbaru, lalu klik **Save**.
4. Ulangi langkah yang sama untuk grafik **Field 2** dengan judul `Grafik Kelembaban Udara (%)`.

#### 2. Membuat Widget `Gauge` (Jarum Pengukur Suhu & Kelembaban)
1. Pada halaman **Private View**, klik tombol **Add Widgets** di bagian atas.
2. Pilih **Gauge** -> klik **Next**.
3. Isi pengaturan **Gauge Suhu**:
   - **Name:** `Gauge Suhu`
   - **Field:** `Field 1`
   - **Min:** `0` | **Max:** `50`
   - Centang **Display Value**
   - **Units:** `°C`
   - **Update Interval:** `15` (detik)
   - Pada bagian **Range** (zona warna), klik **Add Range**:
     - Zona Aman: `0` sampai `27` -> Warna **Green** (Hijau)
     - Zona Waspada/Panas: `27` sampai `50` -> Warna **Red** (Merah)
4. Klik **Create**.
5. Ulangi klik **Add Widgets** -> **Gauge** untuk membuat **Gauge Kelembaban**:
   - **Name:** `Gauge Kelembaban`
   - **Field:** `Field 2`
   - **Min:** `0` | **Max:** `100`
   - Centang **Display Value**, **Units:** `%`, **Update Interval:** `15`.
   - Klik **Create**.

#### 3. Membuat Widget `Numeric Display` (Tampilan Angka Digital)
1. Klik **Add Widgets** -> pilih **Numeric Display** -> klik **Next**.
2. Isi pengaturan:
   - **Name:** `Suhu Saat Ini`
   - **Field:** `Field 1`
   - **Update Interval:** `15`
   - **Units:** `°C`
   - **Data Type:** `Decimal` dengan `1 decimal place`
3. Klik **Create**.
4. Buat satu lagi **Numeric Display** untuk `Kelembaban Saat Ini` menggunakan **Field 2** dan **Units:** `%`.

#### 4. Membuat Widget `Lamp Indicator` (Lampu Peringatan > 27°C)
1. Klik **Add Widgets** -> pilih **Lamp Indicator** -> klik **Next**.
2. Isi pengaturan:
   - **Name:** `Lampu Peringatan Suhu (> 27°C)`
   - **Condition:** pilih **Field 3** -> **is greater than** -> isi **`0`** *(atau langsung pilih **Field 1** -> **is greater than** -> isi **`27`**)*
   - **Update Interval:** `15`
   - **Color:** pilih **Red** (Merah)
3. Klik **Create**.
4. Hasilnya: Lampu indikator di dashboard ThingSpeak akan otomatis menyala merah ketika suhu melewati `27 °C` dan padam ketika suhu kembali aman.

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
Saat suhu terdeteksi di atas `27.0 °C`:
```text
[Device-1] PERINGATAN! Suhu diatas 27 derajat
Perangkat     : Device-1
Suhu saat ini : 28.5 C
Kelembaban    : 65.0 %
Batas aman    : <= 27.0 C
Status        : LED MERAH & Alarm Peringatan AKTIF
```
Saat suhu turun kembali menjadi `<= 27.0 °C`:
```text
[Device-1] INFO: Suhu kembali AMAN
Perangkat     : Device-1
Suhu saat ini : 26.2 C
Kelembaban    : 61.5 %
Status        : LED HIJAU AKTIF
```

### Menggunakan 1 Telegram untuk 2 Device (atau Lebih)
Bisa. Beberapa Raspberry Pi Pico W dapat mengirim notifikasi ke **1 Bot Telegram & 1 Chat ID yang sama** secara bersamaan tanpa bentrok (karena semua perangkat hanya memanggil API kirim pesan `sendMessage`).

Pengaturan di masing-masing Pico W:

| Pengaturan di `main.py` | Pico W #1 | Pico W #2 | Keterangan |
| :--- | :--- | :--- | :--- |
| `DEVICE_NAME` | `"Device-1 (Ruang A)"` | `"Device-2 (Ruang B)"` | Nama perangkat (*device name*) **dibedakan** agar notifikasi Telegram jelas asalnya |
| `TELEGRAM_BOT_TOKEN` | Token Bot Anda | Token Bot **yang sama** | Sama persis |
| `TELEGRAM_CHAT_ID` | Chat ID Anda | Chat ID **yang sama** | Sama persis |
| `THINGSPEAK_API_KEY` | Write Key Channel 1 | Write Key **Channel 2** | **Disarankan pakai 2 Channel berbeda** (1 akun gratis ThingSpeak bisa buat hingga 4 Channel) agar pengiriman tiap 20 detik tidak saling menimpa / terkena limit 15 detik |

---

## 6. Cara Memasang ke Raspberry Pi Pico W Fisik agar Running Otomatis

Di lingkungan MicroPython, Raspberry Pi Pico W memiliki aturan booting bawaan: setiap kali mendapatkan daya listrik, Pico W otomatis mencari dan mengeksekusi file bernama **`main.py`** di direktori utama (*root* `/`) memori flash internalnya — tanpa perlu tersambung ke komputer ataupun aplikasi editor.

### Tahap 1: Pasang Firmware MicroPython di Pico W (Jika Belum Pernah)
1. Tahan tombol putih **BOOTSEL** pada papan Raspberry Pi Pico W.
2. Sambil terus menahan **BOOTSEL**, colokkan kabel **Micro-USB** (kabel data, bukan kabel charger saja) ke komputer/laptop, lalu lepaskan tombol **BOOTSEL**.
3. Di File Explorer Windows akan muncul drive baru bernama **`RPI-RP2`**.
4. Salin file [firmware.uf2](firmware.uf2) ke dalam drive **`RPI-RP2`**.
5. Drive `RPI-RP2` akan tertutup otomatis dan Pico W melakukan restart dengan MicroPython aktif.

### Tahap 2: Sesuaikan Konfigurasi Perangkat & Wi-Fi di `main.py`
Sebelum diunggah ke Pico W fisik, sesuaikan `DEVICE_NAME` (terutama jika memasang 2 device dengan 1 Telegram), serta ganti `WIFI_SSID` dan `WIFI_PASSWORD` dari `Wokwi-GUEST` ke jaringan Wi-Fi asli Anda (catatan: Pico W mendukung Wi-Fi **2.4 GHz**, bukan 5 GHz):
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

### Tahap 4: Uji Running Otomatis Tanpa Laptop
1. Cabut kabel USB Pico W dari laptop.
2. Colokkan kabel USB Pico W ke **adaptor charger HP 5V**, **powerbank**, atau port USB listrik lainnya.
3. Dalam 2–3 detik setelah mendapat listrik:
   - LED Merah, LED Hijau, dan Buzzer berkedip/berbunyi singkat sebagai tanda sistem mulai menyala.
   - LCD 16x2 menyala menampilkan `Monitor DHT22` -> `Wi-Fi Terhubung!` -> langsung memantau suhu dan kelembaban secara otomatis terus-menerus.

> **Tips Mengedit Ulang Setelah Auto-Run Aktif:**
> Jika suatu saat Anda menyambungkan kembali Pico W ke laptop dan ingin mengedit `main.py`, buka **Thonny** lalu klik tombol merah **Stop/Restart backend** (atau tekan `Ctrl+C` di Shell) untuk menghentikan loop sementara, edit file, lalu simpan ulang ke Pico.
