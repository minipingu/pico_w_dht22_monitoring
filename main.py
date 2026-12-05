# ==============================================================================
# main.py - Monitoring Suhu & Kelembaban DHT22 (Raspberry Pi Pico W)
# Kompatibel 100% dengan Simulator Wokwi & Hardware Fisik Raspberry Pi Pico W
# ==============================================================================
# Fitur:
# 1. Pembacaan sensor DHT22 (Suhu & Kelembaban) di GP16
# 2. Indikator Traffic Light LED RYG (Red - Yellow - Green):
#    - LED Hijau  (GP14) -> NORMAL  (Suhu <= 27.0 C dan Kelembaban 40% - 60%)
#    - LED Kuning (GP12) -> WARNING (Suhu 27.1 - 30.0 C atau Kelembaban 30-39.9% / 60.1-70%)
#    - LED Merah  (GP13) -> BAHAYA  (Suhu > 30.0 C atau Kelembaban < 30% / > 70%)
# 3. Buzzer (GP15) berbunyi alarm singkat (~3 detik) saat status BAHAYA + pesan Serial
# 4. LCD 16x2 I2C (GP20 SDA, GP21 SCL):
#    - Baris 1: Status & data real-time ("NORMAL XX°C xx%", "WARNING XX°C xx%", "BAHAYA XX°C xx%")
#    - Baris 2: Running text standalone terus-menerus:
#               "Created by Antigravity with Support by Atem Andakara"
# 5. Berjalan standalone otomatis saat dinyalakan (tanpa perlu Thonny/PC, Wi-Fi non-blocking)
# 6. Kirim data berkala ke ThingSpeak (nomor field dapat disesuaikan per perangkat + status=DEVICE_NAME)
# 7. Kirim notifikasi peringatan otomatis ke Telegram Bot saat status BAHAYA
# ==============================================================================

from machine import Pin, I2C, PWM
import dht
import gc
import network
import time

try:
    import json
except ImportError:
    import ujson as json

try:
    import urequests
except ImportError:
    import requests as urequests

# ==============================================================================
# 0. IDENTITAS PERANGKAT (PENTING JIKA MEMAKAI LEBIH DARI 1 PICO W)
# ==============================================================================
# Jika Anda memiliki 2 device (atau lebih) yang mengirim ke 1 bot Telegram yang sama,
# ubah nama ini di masing-masing Pico W agar jelas asal notifikasinya:
# Contoh Pico 1: "Device-1 (Ruang Server)" | Pico 2: "Device-2 (Gudang)"
DEVICE_NAME = "Device-1"

# ==============================================================================
# 1. PENGATURAN WI-FI
# ==============================================================================
# Di Wokwi Simulator  : SSID = "Wokwi-GUEST", PASSWORD = ""
# Di Pico W Fisik     : Isi SSID dan Password Wi-Fi router Anda (2.4 GHz)
WIFI_SSID = "Wokwi-GUEST"
WIFI_PASSWORD = ""

# ==============================================================================
# 2. PENGATURAN THINGSPEAK
# ==============================================================================
# Dapatkan Write API Key dari: Channel Anda -> Tab "API Keys" di thingspeak.com
THINGSPEAK_API_KEY = "MASUKKAN_WRITE_API_KEY_THINGSPEAK"
THINGSPEAK_URL = "https://api.thingspeak.com/update"
THINGSPEAK_INTERVAL_MS = 20000  # Minimal 15000 ms (15 detik) untuk akun gratis

# Nomor field ThingSpeak (1..8) - sesuaikan per perangkat jika memakai 1 Channel bersama:
# Contoh: Device-1 -> Field 1, 2, 3 | Device-2 -> Field 4, 5, 6
THINGSPEAK_FIELD_SUHU = 1
THINGSPEAK_FIELD_KELEMBABAN = 2
THINGSPEAK_FIELD_STATUS = 3

# ==============================================================================
# 3. PENGATURAN TELEGRAM BOT
# ==============================================================================
# - BOT_TOKEN : Didapat dari @BotFather di Telegram
# - CHAT_ID   : Didapat dari @userinfobot atau API getUpdates
TELEGRAM_ENABLED = True
TELEGRAM_BOT_TOKEN = "MASUKKAN_BOT_TOKEN_TELEGRAM"
TELEGRAM_CHAT_ID = "MASUKKAN_CHAT_ID_TELEGRAM"
TELEGRAM_COOLDOWN_MS = 60000    # Jeda kirim ulang peringatan jika status tetap BAHAYA (60 detik)
TELEGRAM_SEND_RECOVERY = True   # True = kirim info saat kondisi kembali pulih dari BAHAYA

# ==============================================================================
# 4. PENGATURAN AMBANG BATAS SUHU & KELEMBABAN, LCD & PINOUT
# ==============================================================================
# Standar Suhu (°C)
SUHU_AMAN_MAX = 27.0            # NORMAL (Hijau)  : <= 27.0 C
SUHU_WASPADA_MAX = 30.0         # WARNING (Kuning): 27.1 - 30.0 C | BAHAYA (Merah): > 30.0 C

# Standar Kelembaban Relatif (% RH) - Mengacu Permenkes No. 1077/2011 & ASHRAE
KELEMBABAN_AMAN_MIN = 40.0      # NORMAL (Hijau)  : 40.0% - 60.0%
KELEMBABAN_AMAN_MAX = 60.0
KELEMBABAN_WASPADA_MIN = 30.0   # WARNING (Kuning): 30.0% - 39.9% (agak kering) atau 60.1% - 70.0% (agak lembab)
KELEMBABAN_WASPADA_MAX = 70.0   # BAHAYA (Merah)  : < 30.0% (terlalu kering) atau > 70.0% (terlalu lembab)

# Kode level Traffic Light RYG
STATUS_NORMAL = 0               # LED Hijau
STATUS_WARNING = 1              # LED Kuning
STATUS_BAHAYA = 2               # LED Merah

STATUS_LABEL = {
    STATUS_NORMAL: "NORMAL",
    STATUS_WARNING: "WARNING",
    STATUS_BAHAYA: "BAHAYA",
}

# Teks berjalan pada LCD baris ke-2 (bawah)
LCD_RUNNING_TEXT = "Created by Antigravity with Support by Atem Andakara"
SCROLL_BUFFER = LCD_RUNNING_TEXT + "   "

# Pinout Hardware Raspberry Pi Pico W
PIN_DHT = 16                    # GP16 (Pin Fisik 21) -> DHT22 SDA + Resistor 10k ke 3V3
PIN_LED_KUNING = 12             # GP12 (Pin Fisik 16) -> Traffic Light Kuning (Y)
PIN_LED_MERAH = 13              # GP13 (Pin Fisik 17) -> Traffic Light Merah (R)
PIN_LED_HIJAU = 14              # GP14 (Pin Fisik 19) -> Traffic Light Hijau (G)
PIN_BUZZER = 15                 # GP15 (Pin Fisik 20) -> Buzzer (+) / Pin 2 Wokwi
PIN_I2C_SDA = 20                # GP20 (Pin Fisik 26) -> LCD 16x2 I2C SDA
PIN_I2C_SCL = 21                # GP21 (Pin Fisik 27) -> LCD 16x2 I2C SCL

# True = Buzzer Pasif / Wokwi (pakai nada PWM)
# False = Buzzer Aktif DC fisik (pakai sinyal HIGH/LOW biasa)
BUZZER_PASSIVE = True

# Interval internal (non-blocking)
INTERVAL_BACA_DHT_MS = 2000     # Baca DHT22 setiap 2 detik
INTERVAL_SCROLL_LCD_MS = 300    # Kecepatan geser teks berjalan pada baris 2 LCD
INTERVAL_BEEP_BUZZER_MS = 250   # Pola bunyi alarm buzzer (250ms ON / 250ms OFF)
BUZZER_WARN_DURATION_MS = 3000  # Durasi bunyi peringatan buzzer (3 detik) agar tidak bising terus
WIFI_BOOT_WAIT_MS = 8000        # Waktu tunggu Wi-Fi saat booting (tetap menjalankan running text LCD)
INTERVAL_WIFI_RETRY_MS = 30000  # Coba sambung ulang Wi-Fi non-blocking tiap 30 detik jika terputus


# ==============================================================================
# DRIVER MANDIRI LCD 16x2 I2C (PCF8574 + HD44780)
# ==============================================================================
class I2cLcd:
    """Driver standalone LCD 16x2 I2C tanpa perlu file library eksternal."""

    def __init__(self, i2c_bus, addr=0x27):
        self.i2c = i2c_bus
        self.addr = addr
        self._last_l1 = ""
        self._last_l2 = ""
        self._backlight = 0x08

        self.i2c.writeto(self.addr, b"\x00")
        time.sleep_ms(20)
        for _ in range(3):
            self._cmd_nibble(0x30)
            time.sleep_ms(5)
        self._cmd_nibble(0x20)
        self._write(0x28, 0)  # Mode 4-bit, 2 baris, font 5x8
        self._write(0x0C, 0)  # Display ON, kursor OFF
        self.clear()
        self._write(0x06, 0)  # Auto-increment kursor

    def _cmd_nibble(self, val):
        data = (val & 0xF0) | self._backlight
        self.i2c.writeto(self.addr, bytes([data | 0x04]))
        self.i2c.writeto(self.addr, bytes([data]))

    def _write(self, val, mode):
        hi = mode | (val & 0xF0) | self._backlight
        lo = mode | ((val << 4) & 0xF0) | self._backlight
        self.i2c.writeto(self.addr, bytes([hi | 0x04]))
        self.i2c.writeto(self.addr, bytes([hi]))
        self.i2c.writeto(self.addr, bytes([lo | 0x04]))
        self.i2c.writeto(self.addr, bytes([lo]))

    def clear(self):
        self._write(0x01, 0)
        time.sleep_ms(2)
        self._last_l1 = ""
        self._last_l2 = ""

    def _pad16(self, text):
        # MicroPython RP2040 tidak menyediakan str.ljust(), jadi lakukan padding manual
        s = str(text)
        if len(s) >= 16:
            return s[:16]
        return s + (" " * (16 - len(s)))

    def write_lines(self, l1, l2):
        s1 = self._pad16(l1)
        s2 = self._pad16(l2)
        if self._last_l1 != s1:
            self._write(0x80, 0)
            for ch in s1:
                self._write(ord(ch), 1)
            self._last_l1 = s1
        if self._last_l2 != s2:
            self._write(0xC0, 0)
            for ch in s2:
                self._write(ord(ch), 1)
            self._last_l2 = s2


# ==============================================================================
# INISIALISASI PERANGKAT KERAS
# ==============================================================================
# Tunggu singkat agar catu daya stabil saat booting standalone (adaptor/powerbank)
time.sleep_ms(300)

led_merah = Pin(PIN_LED_MERAH, Pin.OUT, value=0)
led_kuning = Pin(PIN_LED_KUNING, Pin.OUT, value=0)
led_hijau = Pin(PIN_LED_HIJAU, Pin.OUT, value=0)
buzzer_pin = Pin(PIN_BUZZER, Pin.OUT, value=0)
buzzer_pwm = None
sensor_dht = dht.DHT22(Pin(PIN_DHT, Pin.IN, Pin.PULL_UP))

i2c = I2C(0, sda=Pin(PIN_I2C_SDA), scl=Pin(PIN_I2C_SCL), freq=100000)
lcd = None


def init_lcd():
    """Inisialisasi atau re-inisialisasi LCD 16x2 I2C secara aman."""
    global lcd
    try:
        alamat_i2c = i2c.scan()
        print("[I2C] Perangkat terdeteksi:", [hex(a) for a in alamat_i2c])
        for addr in (0x27, 0x3F):
            if addr in alamat_i2c:
                lcd = I2cLcd(i2c, addr)
                return True
        if alamat_i2c:
            lcd = I2cLcd(i2c, alamat_i2c[0])
            return True
    except Exception as err:
        print("[LCD] Gagal inisialisasi:", err)
    lcd = None
    return False


init_lcd()


def set_traffic_light(level):
    """Menyalakan tepat 1 LED Traffic Light RYG sesuai level kondisi."""
    led_hijau.value(1 if level == STATUS_NORMAL else 0)
    led_kuning.value(1 if level == STATUS_WARNING else 0)
    led_merah.value(1 if level == STATUS_BAHAYA else 0)


def matikan_semua_led():
    """Mematikan seluruh LED Traffic Light RYG."""
    led_hijau.value(0)
    led_kuning.value(0)
    led_merah.value(0)


def set_buzzer(aktif, freq=2400, lepas_pwm=False):
    """Nyalakan atau matikan buzzer (mendukung pasif PWM dan aktif DC)."""
    global buzzer_pwm
    if BUZZER_PASSIVE:
        if aktif:
            if buzzer_pwm is None:
                buzzer_pwm = PWM(buzzer_pin)
            buzzer_pwm.freq(freq)
            buzzer_pwm.duty_u16(32768)
        else:
            if buzzer_pwm is not None:
                buzzer_pwm.duty_u16(0)
                if lepas_pwm:
                    buzzer_pwm.deinit()
                    buzzer_pwm = None
            buzzer_pin.value(0)
    else:
        buzzer_pin.value(1 if aktif else 0)


def tampilkan_lcd(baris1, baris2):
    global lcd
    if lcd is None:
        init_lcd()
    if lcd is not None:
        try:
            lcd.write_lines(baris1, baris2)
        except Exception as err:
            print("[LCD] Gagal menulis:", err)
            lcd = None


def uji_awal_perangkat():
    """Uji berurutan Traffic Light R-Y-G dan buzzer saat booting untuk verifikasi wiring."""
    matikan_semua_led()
    for led in (led_merah, led_kuning, led_hijau):
        led.value(1)
        time.sleep_ms(140)
        led.value(0)
    set_buzzer(True, 2000)
    time.sleep_ms(120)
    set_buzzer(False, lepas_pwm=True)


# ==============================================================================
# EVALUASI KONDISI SUHU & KELEMBABAN (TRAFFIC LIGHT RYG)
# ==============================================================================
def evaluasi_kondisi(suhu, kelembaban):
    """
    Menentukan level Traffic Light (NORMAL=0, WARNING=1, BAHAYA=2) dan alasannya
    berdasarkan kombinasi suhu dan kelembaban relatif (% RH).
    """
    alasan_bahaya = []
    if suhu > SUHU_WASPADA_MAX:
        alasan_bahaya.append("Suhu > {:.1f}C".format(SUHU_WASPADA_MAX))
    if kelembaban < KELEMBABAN_WASPADA_MIN:
        alasan_bahaya.append("Lembab < {:.0f}% (Kering)".format(KELEMBABAN_WASPADA_MIN))
    elif kelembaban > KELEMBABAN_WASPADA_MAX:
        alasan_bahaya.append("Lembab > {:.0f}% (Basah)".format(KELEMBABAN_WASPADA_MAX))

    if alasan_bahaya:
        return STATUS_BAHAYA, ", ".join(alasan_bahaya)

    alasan_warning = []
    if suhu > SUHU_AMAN_MAX:
        alasan_warning.append("Suhu {:.1f}-{:.1f}C".format(SUHU_AMAN_MAX, SUHU_WASPADA_MAX))
    if kelembaban < KELEMBABAN_AMAN_MIN:
        alasan_warning.append("Lembab {:.0f}-{:.0f}% (Agak Kering)".format(
            KELEMBABAN_WASPADA_MIN, KELEMBABAN_AMAN_MIN
        ))
    elif kelembaban > KELEMBABAN_AMAN_MAX:
        alasan_warning.append("Lembab {:.0f}-{:.0f}% (Agak Lembab)".format(
            KELEMBABAN_AMAN_MAX, KELEMBABAN_WASPADA_MAX
        ))

    if alasan_warning:
        return STATUS_WARNING, ", ".join(alasan_warning)

    return STATUS_NORMAL, "Suhu & Kelembaban Ideal"


# ==============================================================================
# JARINGAN WI-FI, THINGSPEAK & TELEGRAM (NON-BLOCKING UNTUK STANDALONE)
# ==============================================================================
wlan = network.WLAN(network.STA_IF)


def mulai_konek_wifi_nonblocking():
    """Memulai koneksi Wi-Fi secara non-blocking agar LCD running text tetap halus."""
    if not WIFI_SSID:
        return False
    try:
        wlan.active(True)
        try:
            # Matikan mode hemat daya CYW43 agar koneksi lebih stabil di Pico W fisik
            wlan.config(pm=0xA11140)
        except Exception:
            pass

        if wlan.isconnected():
            return True

        try:
            wlan.disconnect()
        except Exception:
            pass
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        print("[Wi-Fi] Memulai koneksi ke '{}'...".format(WIFI_SSID))
        return True
    except Exception as err:
        print("[Wi-Fi] Error saat memulai koneksi:", err)
        return False


def _http_get(url):
    """HTTP GET defensif agar kompatibel dengan berbagai versi urequests."""
    gc.collect()
    resp = None
    try:
        try:
            resp = urequests.get(url, timeout=6)
        except TypeError:
            resp = urequests.get(url)
        status = resp.status_code
        body = resp.text
        return status, body
    finally:
        if resp is not None:
            resp.close()
        gc.collect()


def _http_post_json(url, payload):
    """HTTP POST JSON defensif agar kompatibel dengan berbagai versi urequests."""
    gc.collect()
    resp = None
    body_bytes = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    try:
        try:
            resp = urequests.post(url, data=body_bytes, headers=headers, timeout=6)
        except TypeError:
            resp = urequests.post(url, data=body_bytes, headers=headers)
        status = resp.status_code
        body = resp.text
        return status, body
    finally:
        if resp is not None:
            resp.close()
        gc.collect()


def thingspeak_siap():
    return bool(THINGSPEAK_API_KEY and "MASUKKAN_" not in THINGSPEAK_API_KEY)


def telegram_siap():
    return bool(
        TELEGRAM_ENABLED
        and TELEGRAM_BOT_TOKEN
        and "MASUKKAN_" not in TELEGRAM_BOT_TOKEN
        and TELEGRAM_CHAT_ID
        and "MASUKKAN_" not in str(TELEGRAM_CHAT_ID)
    )


def _url_encode(text):
    """Percent-encode string sederhana yang kompatibel penuh dengan MicroPython."""
    aman = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~"
    hasil = []
    for ch in str(text):
        if ch in aman:
            hasil.append(ch)
        elif ch == " ":
            hasil.append("%20")
        else:
            for b in ch.encode("utf-8"):
                hasil.append("%{:02X}".format(b))
    return "".join(hasil)


def kirim_thingspeak(suhu, kelembaban, status_level):
    """Mengirim suhu, kelembaban, level status (0/1/2), dan status=DEVICE_NAME ke ThingSpeak."""
    if not thingspeak_siap():
        return False
    if not wlan.isconnected():
        print("[ThingSpeak] Dilewati: Wi-Fi belum terhubung.")
        return False

    f_suhu = int(THINGSPEAK_FIELD_SUHU)
    f_lembab = int(THINGSPEAK_FIELD_KELEMBABAN)
    f_status = int(THINGSPEAK_FIELD_STATUS)

    url = "{}?api_key={}&field{}={:.1f}&field{}={:.1f}&field{}={}&status={}".format(
        THINGSPEAK_URL,
        THINGSPEAK_API_KEY.strip(),
        f_suhu, suhu,
        f_lembab, kelembaban,
        f_status, status_level,
        _url_encode(DEVICE_NAME),
    )
    try:
        status, text = _http_get(url)
        if status == 200 and text.strip() != "0":
            print("[ThingSpeak] Terkirim (Entry ID: {}, Device: {}) -> field{}={:.1f} | field{}={:.1f} | field{}={}".format(
                text.strip(), DEVICE_NAME, f_suhu, suhu, f_lembab, kelembaban, f_status, status_level
            ))
            return True
        print("[ThingSpeak] Gagal / Rate limit (HTTP {}, Resp: {})".format(status, text.strip()))
    except Exception as err:
        print("[ThingSpeak] Error koneksi:", err)
    return False


def kirim_telegram(pesan):
    """Mengirim pesan notifikasi ke Bot Telegram."""
    if not telegram_siap():
        return False
    if not wlan.isconnected():
        print("[Telegram] Dilewati: Wi-Fi belum terhubung.")
        return False

    url = "https://api.telegram.org/bot{}/sendMessage".format(TELEGRAM_BOT_TOKEN.strip())
    payload = {
        "chat_id": str(TELEGRAM_CHAT_ID).strip(),
        "text": pesan,
    }
    try:
        status, text = _http_post_json(url, payload)
        if status == 200:
            print("[Telegram] Notifikasi berhasil terkirim!")
            return True
        print("[Telegram] Gagal kirim (HTTP {}): {}".format(status, text))
    except Exception as err:
        print("[Telegram] Error koneksi:", err)
    return False


# ==============================================================================
# PEMFORMATAN TAMPILAN LCD 16x2
# ==============================================================================
def format_baris_status(level, suhu, kelembaban):
    """
    Memformat baris ke-1 LCD (maks 16 kolom):
    - Hijau  : NORMAL XX°C xx%
    - Kuning : WARNING XX°C xx%
    - Merah  : BAHAYA XX°C xx%
    """
    label = STATUS_LABEL.get(level, "STATUS")
    s_int = int(round(suhu))
    k_int = int(round(kelembaban))
    # Gunakan 0xDF (\xdf) untuk simbol derajat pada karakter ROM HD44780 A00
    teks = "{} {}\xdfC {}%".format(label, s_int, k_int)
    if len(teks) > 16:
        teks = "{} {}\xdfC{}%".format(label, s_int, k_int)
    if len(teks) > 16:
        teks = "{}{}C{}%".format(label, s_int, k_int)
    return teks


def teks_scroll_bawah(offset):
    """Mengambil potongan 16 karakter untuk teks berjalan pada baris ke-2 LCD."""
    panjang = len(SCROLL_BUFFER)
    ganda = SCROLL_BUFFER + SCROLL_BUFFER
    mulai = offset % panjang
    return ganda[mulai : mulai + 16]


def jeda_dengan_scroll(durasi_ms, baris1, scroll_offset, berhenti_jika=None):
    """Menunggu durasi_ms (atau hingga berhenti_jika() True) sambil terus menggeser baris 2 LCD."""
    mulai = time.ticks_ms()
    terakhir_scroll = mulai
    tampilkan_lcd(baris1, teks_scroll_bawah(scroll_offset))
    while time.ticks_diff(time.ticks_ms(), mulai) < durasi_ms:
        if berhenti_jika is not None and berhenti_jika():
            break
        sekarang = time.ticks_ms()
        if time.ticks_diff(sekarang, terakhir_scroll) >= INTERVAL_SCROLL_LCD_MS:
            terakhir_scroll = sekarang
            scroll_offset = (scroll_offset + 1) % len(SCROLL_BUFFER)
            tampilkan_lcd(baris1, teks_scroll_bawah(scroll_offset))
        time.sleep_ms(40)
    return scroll_offset


# ==============================================================================
# PROGRAM UTAMA
# ==============================================================================
def main():
    print("============================================================")
    print(" MONITORING SUHU & KELEMBABAN DHT22 - TRAFFIC LIGHT RYG")
    print(" Perangkat : {}".format(DEVICE_NAME))
    print(" NORMAL  (Hijau) : Suhu <= {:.1f} C & Lembab {:.0f}-{:.0f}%".format(
        SUHU_AMAN_MAX, KELEMBABAN_AMAN_MIN, KELEMBABAN_AMAN_MAX
    ))
    print(" WARNING (Kuning): Suhu {:.1f}-{:.1f} C / Lembab {:.0f}-{:.0f}% atau {:.0f}-{:.0f}%".format(
        SUHU_AMAN_MAX + 0.1, SUHU_WASPADA_MAX,
        KELEMBABAN_WASPADA_MIN, KELEMBABAN_AMAN_MIN - 1,
        KELEMBABAN_AMAN_MAX + 1, KELEMBABAN_WASPADA_MAX
    ))
    print(" BAHAYA  (Merah) : Suhu > {:.1f} C / Lembab < {:.0f}% atau > {:.0f}%".format(
        SUHU_WASPADA_MAX, KELEMBABAN_WASPADA_MIN, KELEMBABAN_WASPADA_MAX
    ))
    print("============================================================")

    if not thingspeak_siap():
        print("[Info] ThingSpeak belum dikonfigurasi (isi THINGSPEAK_API_KEY di main.py).")
    if TELEGRAM_ENABLED and not telegram_siap():
        print("[Info] Telegram belum dikonfigurasi (isi TELEGRAM_BOT_TOKEN & TELEGRAM_CHAT_ID di main.py).")

    uji_awal_perangkat()

    scroll_offset = 0
    if mulai_konek_wifi_nonblocking():
        scroll_offset = jeda_dengan_scroll(
            WIFI_BOOT_WAIT_MS, "Konek Wi-Fi...", scroll_offset, berhenti_jika=wlan.isconnected
        )

        if wlan.isconnected():
            ip_addr = wlan.ifconfig()[0]
            print("[Wi-Fi] Terhubung! Konfigurasi IP:", wlan.ifconfig())
            scroll_offset = jeda_dengan_scroll(1200, ip_addr, scroll_offset)
        else:
            print("[Wi-Fi] Belum terhubung saat boot (Mode Standalone tetap berjalan).")
            scroll_offset = jeda_dengan_scroll(1000, "Mode Standalone", scroll_offset)
    else:
        print("[Wi-Fi] WIFI_SSID kosong, berjalan dalam Mode Standalone.")
        scroll_offset = jeda_dengan_scroll(1000, "Mode Standalone", scroll_offset)

    # Tunggu sebentar agar DHT22 siap sambil tetap menggulir running text baris 2
    scroll_offset = jeda_dengan_scroll(1200, "Membaca DHT22...", scroll_offset)

    suhu = None
    kelembaban = None
    status_level = STATUS_NORMAL
    status_sebelumnya = STATUS_NORMAL
    alasan_status = "Menunggu data"
    baris1_aktif = "Membaca DHT22..."

    buzzer_state = False
    buzzer_warn_active = False
    buzzer_warn_start_ms = None

    # Penanda waktu non-blocking
    last_dht_ms = None
    last_scroll_ms = time.ticks_ms()
    last_beep_ms = time.ticks_ms()
    last_ts_ms = None
    last_tg_attempt_ms = None
    tg_next_wait_ms = TELEGRAM_COOLDOWN_MS
    last_wifi_retry_ms = time.ticks_ms()

    while True:
        sekarang = time.ticks_ms()

        # 1. Reconnect Wi-Fi non-blocking (tidak pernah membekukan running text LCD)
        if WIFI_SSID and not wlan.isconnected():
            if time.ticks_diff(sekarang, last_wifi_retry_ms) >= INTERVAL_WIFI_RETRY_MS:
                last_wifi_retry_ms = sekarang
                mulai_konek_wifi_nonblocking()

        # 2. Baca sensor DHT22 setiap 2 detik
        if last_dht_ms is None or time.ticks_diff(sekarang, last_dht_ms) >= INTERVAL_BACA_DHT_MS:
            last_dht_ms = sekarang
            try:
                sensor_dht.measure()
                suhu = sensor_dht.temperature()
                kelembaban = sensor_dht.humidity()

                status_sebelumnya = status_level
                status_level, alasan_status = evaluasi_kondisi(suhu, kelembaban)

                # Kontrol Traffic Light RYG & Buzzer langsung
                set_traffic_light(status_level)

                if status_level == STATUS_BAHAYA:
                    if status_sebelumnya != STATUS_BAHAYA:
                        buzzer_warn_active = True
                        buzzer_warn_start_ms = None
                        buzzer_state = False
                    print("[BAHAYA] Suhu: {:.1f} C | Lembab: {:.1f} % | {}".format(
                        suhu, kelembaban, alasan_status
                    ))
                else:
                    buzzer_warn_active = False
                    buzzer_warn_start_ms = None
                    buzzer_state = False
                    set_buzzer(False, lepas_pwm=True)
                    tag = STATUS_LABEL[status_level]
                    print("[{}] Suhu: {:.1f} C | Lembab: {:.1f} % | {}".format(
                        tag, suhu, kelembaban, alasan_status
                    ))

                # Perbarui baris 1 LCD segera; baris 2 tetap running text
                baris1_aktif = format_baris_status(status_level, suhu, kelembaban)
                tampilkan_lcd(baris1_aktif, teks_scroll_bawah(scroll_offset))

                # Notifikasi Telegram saat status BAHAYA (Merah)
                if status_level == STATUS_BAHAYA:
                    perlu_kirim_tg = (
                        status_sebelumnya != STATUS_BAHAYA
                        or last_tg_attempt_ms is None
                        or time.ticks_diff(sekarang, last_tg_attempt_ms) >= tg_next_wait_ms
                    )
                    if perlu_kirim_tg and telegram_siap():
                        set_buzzer(False)
                        pesan_tg = (
                            "[{}] BAHAYA! Kondisi Lingkungan Melebihi Batas\n"
                            "Perangkat     : {}\n"
                            "Suhu saat ini : {:.1f} C (Normal <= {:.1f} C)\n"
                            "Kelembaban    : {:.1f} % (Ideal {:.0f}-{:.0f} %)\n"
                            "Penyebab      : {}\n"
                            "Status        : LED MERAH (BAHAYA) & Alarm AKTIF"
                        ).format(
                            DEVICE_NAME, DEVICE_NAME,
                            suhu, SUHU_AMAN_MAX,
                            kelembaban, KELEMBABAN_AMAN_MIN, KELEMBABAN_AMAN_MAX,
                            alasan_status,
                        )
                        sukses_tg = kirim_telegram(pesan_tg)
                        sekarang = time.ticks_ms()
                        last_tg_attempt_ms = sekarang
                        tg_next_wait_ms = TELEGRAM_COOLDOWN_MS if sukses_tg else 15000
                elif status_sebelumnya == STATUS_BAHAYA and TELEGRAM_SEND_RECOVERY:
                    if telegram_siap():
                        warna_aktif = "HIJAU (NORMAL)" if status_level == STATUS_NORMAL else "KUNING (WARNING)"
                        pesan_pulih = (
                            "[{}] INFO: Kondisi Kembali {}\n"
                            "Perangkat     : {}\n"
                            "Suhu saat ini : {:.1f} C\n"
                            "Kelembaban    : {:.1f} %\n"
                            "Keterangan    : {}\n"
                            "Status        : LED {} AKTIF"
                        ).format(
                            DEVICE_NAME, STATUS_LABEL[status_level],
                            DEVICE_NAME, suhu, kelembaban, alasan_status, warna_aktif
                        )
                        kirim_telegram(pesan_pulih)
                        sekarang = time.ticks_ms()
                    last_tg_attempt_ms = None
                    tg_next_wait_ms = TELEGRAM_COOLDOWN_MS

            except Exception as err:
                print("[DHT22] Gagal membaca sensor:", err)
                if suhu is None:
                    baris1_aktif = "Error DHT22!"
                    tampilkan_lcd(baris1_aktif, teks_scroll_bawah(scroll_offset))

        # 3. Running text LCD baris 2 terus berjalan halus dalam kondisi apa pun
        if time.ticks_diff(sekarang, last_scroll_ms) >= INTERVAL_SCROLL_LCD_MS:
            last_scroll_ms = sekarang
            scroll_offset = (scroll_offset + 1) % len(SCROLL_BUFFER)
            tampilkan_lcd(baris1_aktif, teks_scroll_bawah(scroll_offset))

        # 4. Pola bunyi putus-putus buzzer maksimal 3 detik saat status BAHAYA baru aktif
        if status_level == STATUS_BAHAYA and buzzer_warn_active:
            if buzzer_warn_start_ms is None:
                buzzer_warn_start_ms = sekarang
                last_beep_ms = sekarang
                buzzer_state = True
                set_buzzer(True, 2400)
            elif time.ticks_diff(sekarang, buzzer_warn_start_ms) >= BUZZER_WARN_DURATION_MS:
                buzzer_warn_active = False
                buzzer_state = False
                set_buzzer(False, lepas_pwm=True)
                print("[BUZZER] Peringatan suara selesai (3 detik), LED Merah & LCD tetap aktif.")
            elif time.ticks_diff(sekarang, last_beep_ms) >= INTERVAL_BEEP_BUZZER_MS:
                last_beep_ms = sekarang
                buzzer_state = not buzzer_state
                set_buzzer(buzzer_state, 2400)

        # 5. Kirim data berkala ke ThingSpeak (minimal tiap 15+ detik)
        if suhu is not None and (last_ts_ms is None or time.ticks_diff(sekarang, last_ts_ms) >= THINGSPEAK_INTERVAL_MS):
            last_ts_ms = sekarang
            set_buzzer(False)
            kirim_thingspeak(suhu, kelembaban, status_level)

        time.sleep_ms(40)


if __name__ == "__main__":
    while True:
        try:
            main()
        except Exception as fatal_err:
            # Pengaman agar perangkat standalone otomatis pulih jika terjadi error tak terduga
            print("[SISTEM] Error tak terduga, restart loop dalam 3 detik:", fatal_err)
            set_buzzer(False, lepas_pwm=True)
            time.sleep_ms(3000)
