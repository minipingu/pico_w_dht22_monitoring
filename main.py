# ==============================================================================
# main.py - Monitoring Suhu & Kelembaban DHT22 (Raspberry Pi Pico W)
# Kompatibel 100% dengan Simulator Wokwi & Hardware Fisik Raspberry Pi Pico W
# ==============================================================================
# Fitur:
# 1. Pembacaan sensor DHT22 (Suhu & Kelembaban) di GP16
# 2. Indikator 2 LED:
#    - LED Hijau (GP14) menyala saat suhu aman (<= 27.0 C)
#    - LED Merah (GP13) menyala saat suhu diatas 27.0 C
# 3. Buzzer (GP15) berbunyi alarm singkat (~3 detik) saat suhu > 27.0 C + pesan Serial
# 4. LCD 16x2 I2C (GP20 SDA, GP21 SCL):
#    - Aman   -> Baris 1: "Status: AMAN" | Baris 2: Suhu & Kelembaban
#    - Bahaya -> Baris 1: Teks berjalan "PERINGATAN! Suhu diatas 27 derajat"
#                Baris 2: Suhu & Kelembaban (tetap stabil)
# 5. Koneksi Wi-Fi terkonfigurasi di bagian atas kode
# 6. Kirim data berkala ke ThingSpeak (Field 1: Suhu, Field 2: Kelembaban, Field 3: Alarm)
# 7. Kirim notifikasi peringatan otomatis ke Telegram Bot saat suhu > 27.0 C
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
# Di Pico W Fisik     : Isi SSID dan Password Wi-Fi router Anda
WIFI_SSID = "Wokwi-GUEST"
WIFI_PASSWORD = ""

# ==============================================================================
# 2. PENGATURAN THINGSPEAK
# ==============================================================================
# Dapatkan Write API Key dari: Channel Anda -> Tab "API Keys" di thingspeak.com
THINGSPEAK_API_KEY = "MASUKKAN_WRITE_API_KEY_THINGSPEAK"
THINGSPEAK_URL = "https://api.thingspeak.com/update"
THINGSPEAK_INTERVAL_MS = 20000  # Minimal 15000 ms (15 detik) untuk akun gratis

# ==============================================================================
# 3. PENGATURAN TELEGRAM BOT
# ==============================================================================
# - BOT_TOKEN : Didapat dari @BotFather di Telegram
# - CHAT_ID   : Didapat dari @userinfobot atau API getUpdates
TELEGRAM_ENABLED = True
TELEGRAM_BOT_TOKEN = "MASUKKAN_BOT_TOKEN_TELEGRAM"
TELEGRAM_CHAT_ID = "MASUKKAN_CHAT_ID_TELEGRAM"
TELEGRAM_COOLDOWN_MS = 60000    # Jeda kirim ulang peringatan jika suhu tetap > 27 C (60 detik)
TELEGRAM_SEND_RECOVERY = True   # True = kirim info saat suhu kembali aman (<= 27 C)

# ==============================================================================
# 4. PENGATURAN SENSOR, AMBANG BATAS & PINOUT
# ==============================================================================
SUHU_BATAS = 27.0               # Batas suhu aman maksimal (derajat Celsius)
PESAN_PERINGATAN = "PERINGATAN! Suhu diatas 27 derajat"

PIN_DHT = 16                    # GP16 (Pin Fisik 21) -> DHT22 SDA + Resistor 10k ke 3V3
PIN_LED_MERAH = 13              # GP13 (Pin Fisik 17) -> R 220 Ohm -> LED Merah
PIN_LED_HIJAU = 14              # GP14 (Pin Fisik 19) -> R 220 Ohm -> LED Hijau
PIN_BUZZER = 15                 # GP15 (Pin Fisik 20) -> Buzzer (+) / Pin 2 Wokwi
PIN_I2C_SDA = 20                # GP20 (Pin Fisik 26) -> LCD 16x2 I2C SDA
PIN_I2C_SCL = 21                # GP21 (Pin Fisik 27) -> LCD 16x2 I2C SCL

# True = Buzzer Pasif / Wokwi (pakai nada PWM)
# False = Buzzer Aktif DC fisik (pakai sinyal HIGH/LOW biasa)
BUZZER_PASSIVE = True

# Interval internal (non-blocking)
INTERVAL_BACA_DHT_MS = 2000     # Baca DHT22 setiap 2 detik
INTERVAL_SCROLL_LCD_MS = 350    # Kecepatan geser teks peringatan pada baris 1 LCD
INTERVAL_BEEP_BUZZER_MS = 250   # Pola bunyi alarm buzzer (250ms ON / 250ms OFF)
BUZZER_WARN_DURATION_MS = 3000  # Durasi bunyi peringatan buzzer (3 detik) agar tidak bising terus
INTERVAL_WIFI_RETRY_MS = 30000  # Coba sambung ulang Wi-Fi tiap 30 detik jika terputus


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
led_merah = Pin(PIN_LED_MERAH, Pin.OUT, value=0)
led_hijau = Pin(PIN_LED_HIJAU, Pin.OUT, value=0)
buzzer_pin = Pin(PIN_BUZZER, Pin.OUT, value=0)
buzzer_pwm = None
sensor_dht = dht.DHT22(Pin(PIN_DHT, Pin.IN, Pin.PULL_UP))

i2c = I2C(0, sda=Pin(PIN_I2C_SDA), scl=Pin(PIN_I2C_SCL), freq=100000)
lcd = None

try:
    alamat_i2c = i2c.scan()
    print("[I2C] Perangkat terdeteksi:", [hex(a) for a in alamat_i2c])
    for addr in (0x27, 0x3F):
        if addr in alamat_i2c:
            lcd = I2cLcd(i2c, addr)
            break
    if lcd is None and alamat_i2c:
        lcd = I2cLcd(i2c, alamat_i2c[0])
except Exception as err:
    print("[LCD] Gagal inisialisasi:", err)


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
    if lcd is not None:
        try:
            lcd.write_lines(baris1, baris2)
        except Exception as err:
            print("[LCD] Gagal menulis:", err)


def uji_awal_perangkat():
    """Uji singkat LED dan buzzer saat booting untuk verifikasi wiring."""
    led_hijau.value(1)
    led_merah.value(1)
    set_buzzer(True, 2000)
    time.sleep_ms(120)
    set_buzzer(False, lepas_pwm=True)
    led_hijau.value(0)
    led_merah.value(0)


# ==============================================================================
# JARINGAN WI-FI, THINGSPEAK & TELEGRAM
# ==============================================================================
wlan = network.WLAN(network.STA_IF)


def konek_wifi(timeout_detik=15):
    """Menghubungkan Raspberry Pi Pico W ke Wi-Fi."""
    if not WIFI_SSID:
        print("[Wi-Fi] WIFI_SSID masih kosong, berjalan dalam mode offline.")
        return False

    wlan.active(True)
    try:
        # Matikan mode hemat daya CYW43 agar koneksi lebih stabil di Pico W fisik
        wlan.config(pm=0xA11140)
    except Exception:
        pass

    if wlan.isconnected():
        return True

    print("[Wi-Fi] Menghubungkan ke '{}'...".format(WIFI_SSID), end="")
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)

    mulai = time.ticks_ms()
    while not wlan.isconnected():
        if time.ticks_diff(time.ticks_ms(), mulai) >= timeout_detik * 1000:
            break
        print(".", end="")
        time.sleep_ms(500)

    print("")
    if wlan.isconnected():
        print("[Wi-Fi] Terhubung! Konfigurasi IP:", wlan.ifconfig())
        return True

    print("[Wi-Fi] Gagal terhubung dalam {} detik (Mode Lokal tetap berjalan).".format(timeout_detik))
    return False


def _http_get(url):
    """HTTP GET defensif agar kompatibel dengan berbagai versi urequests."""
    gc.collect()
    resp = None
    try:
        try:
            resp = urequests.get(url, timeout=8)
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
            resp = urequests.post(url, data=body_bytes, headers=headers, timeout=8)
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


def kirim_thingspeak(suhu, kelembaban, status_bahaya):
    """Mengirim suhu, kelembaban, dan status alarm ke ThingSpeak."""
    if not thingspeak_siap():
        return False
    if not wlan.isconnected():
        print("[ThingSpeak] Dilewati: Wi-Fi belum terhubung.")
        return False

    alarm_num = 1 if status_bahaya else 0
    url = "{}?api_key={}&field1={:.1f}&field2={:.1f}&field3={}".format(
        THINGSPEAK_URL, THINGSPEAK_API_KEY.strip(), suhu, kelembaban, alarm_num
    )
    try:
        status, text = _http_get(url)
        if status == 200 and text.strip() != "0":
            print("[ThingSpeak] Terkirim (Entry ID: {}) -> Suhu: {:.1f} C | Lembab: {:.1f} % | Alarm: {}".format(
                text.strip(), suhu, kelembaban, alarm_num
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
SCROLL_BUFFER = PESAN_PERINGATAN + "   "


def format_baris_sensor(suhu, kelembaban):
    """Memformat suhu & kelembaban agar selalu muat di 16 kolom LCD baris ke-2."""
    # Gunakan 0xDF (\xdf) untuk simbol derajat pada HD44780 A00 (termasuk Wokwi LCD1602)
    teks = "S:{:.1f}\xdfC K:{:.1f}%".format(suhu, kelembaban)
    if len(teks) > 16:
        teks = "S:{:.1f}\xdfC K:{:.0f}%".format(suhu, kelembaban)
    return teks


def teks_scroll_peringatan(offset):
    """Mengambil potongan 16 karakter untuk teks berjalan pada baris ke-1 LCD."""
    panjang = len(SCROLL_BUFFER)
    ganda = SCROLL_BUFFER + SCROLL_BUFFER
    mulai = offset % panjang
    return ganda[mulai : mulai + 16]


# ==============================================================================
# PROGRAM UTAMA
# ==============================================================================
def main():
    print("============================================================")
    print(" SISTEM MONITORING SUHU & KELEMBABAN DHT22 (PI PICO W)")
    print(" Perangkat : {}".format(DEVICE_NAME))
    print(" Batas Aman: <= {:.1f} C | Peringatan: > {:.1f} C".format(SUHU_BATAS, SUHU_BATAS))
    print("============================================================")

    if not thingspeak_siap():
        print("[Info] ThingSpeak belum dikonfigurasi (isi THINGSPEAK_API_KEY di main.py).")
    if TELEGRAM_ENABLED and not telegram_siap():
        print("[Info] Telegram belum dikonfigurasi (isi TELEGRAM_BOT_TOKEN & TELEGRAM_CHAT_ID di main.py).")

    uji_awal_perangkat()
    tampilkan_lcd("Monitor DHT22", "Konek Wi-Fi...")

    if konek_wifi(timeout_detik=15):
        ip_addr = wlan.ifconfig()[0]
        tampilkan_lcd("Wi-Fi Terhubung!", ip_addr)
        time.sleep_ms(1500)
    else:
        tampilkan_lcd("Wi-Fi Gagal!", "Mode Lokal Aktif")
        time.sleep_ms(1500)

    # Tunggu sebentar agar sensor DHT22 siap memberi pembacaan pertama yang valid
    tampilkan_lcd("Membaca DHT22...", "Mohon tunggu...")
    time.sleep_ms(1500)

    suhu = None
    kelembaban = None
    status_bahaya = False
    status_bahaya_sebelumnya = False
    scroll_offset = 0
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

        # 1. Coba sambung ulang Wi-Fi secara berkala jika terputus
        if not wlan.isconnected() and time.ticks_diff(sekarang, last_wifi_retry_ms) >= INTERVAL_WIFI_RETRY_MS:
            last_wifi_retry_ms = sekarang
            set_buzzer(False)
            konek_wifi(timeout_detik=8)
            sekarang = time.ticks_ms()

        # 2. Baca sensor DHT22 setiap 2 detik
        if last_dht_ms is None or time.ticks_diff(sekarang, last_dht_ms) >= INTERVAL_BACA_DHT_MS:
            last_dht_ms = sekarang
            try:
                sensor_dht.measure()
                suhu = sensor_dht.temperature()
                kelembaban = sensor_dht.humidity()

                status_bahaya_sebelumnya = status_bahaya
                status_bahaya = suhu > SUHU_BATAS

                # Kontrol LED & Buzzer langsung (respons cepat sebelum proses jaringan)
                if status_bahaya:
                    led_merah.value(1)
                    led_hijau.value(0)
                    if not status_bahaya_sebelumnya:
                        scroll_offset = 0
                        buzzer_warn_active = True
                        buzzer_warn_start_ms = None
                        buzzer_state = False
                    print("[ALARM] {} | Suhu: {:.1f} C | Kelembaban: {:.1f} %".format(
                        PESAN_PERINGATAN, suhu, kelembaban
                    ))
                else:
                    led_hijau.value(1)
                    led_merah.value(0)
                    buzzer_warn_active = False
                    buzzer_warn_start_ms = None
                    buzzer_state = False
                    set_buzzer(False, lepas_pwm=True)
                    print("[AMAN] Suhu: {:.1f} C | Kelembaban: {:.1f} %".format(suhu, kelembaban))

                # Perbarui LCD segera
                baris2 = format_baris_sensor(suhu, kelembaban)
                if status_bahaya:
                    baris1 = teks_scroll_peringatan(scroll_offset)
                else:
                    baris1 = "Status: AMAN"
                tampilkan_lcd(baris1, baris2)

                # Kirim notifikasi Telegram saat suhu > 27 C (segera saat transisi atau setelah cooldown)
                if status_bahaya:
                    perlu_kirim_tg = (
                        not status_bahaya_sebelumnya
                        or last_tg_attempt_ms is None
                        or time.ticks_diff(sekarang, last_tg_attempt_ms) >= tg_next_wait_ms
                    )
                    if perlu_kirim_tg and telegram_siap():
                        set_buzzer(False)  # Jeda buzzer agar tidak macet menyala saat request jaringan
                        pesan_tg = (
                            "[{}] PERINGATAN! Suhu diatas 27 derajat\n"
                            "Perangkat     : {}\n"
                            "Suhu saat ini : {:.1f} C\n"
                            "Kelembaban    : {:.1f} %\n"
                            "Batas aman    : <= {:.1f} C\n"
                            "Status        : LED MERAH & Alarm Peringatan AKTIF"
                        ).format(DEVICE_NAME, DEVICE_NAME, suhu, kelembaban, SUHU_BATAS)
                        sukses_tg = kirim_telegram(pesan_tg)
                        sekarang = time.ticks_ms()
                        last_tg_attempt_ms = sekarang
                        tg_next_wait_ms = TELEGRAM_COOLDOWN_MS if sukses_tg else 15000
                elif status_bahaya_sebelumnya and TELEGRAM_SEND_RECOVERY:
                    if telegram_siap():
                        pesan_pulih = (
                            "[{}] INFO: Suhu kembali AMAN\n"
                            "Perangkat     : {}\n"
                            "Suhu saat ini : {:.1f} C\n"
                            "Kelembaban    : {:.1f} %\n"
                            "Status        : LED HIJAU AKTIF"
                        ).format(DEVICE_NAME, DEVICE_NAME, suhu, kelembaban)
                        kirim_telegram(pesan_pulih)
                        sekarang = time.ticks_ms()
                    last_tg_attempt_ms = None
                    tg_next_wait_ms = TELEGRAM_COOLDOWN_MS

            except Exception as err:
                print("[DHT22] Gagal membaca sensor:", err)
                if suhu is None:
                    tampilkan_lcd("Error Sensor!", "Cek Kabel DHT22")

        # 3. Animasi teks berjalan LCD baris 1 saat kondisi peringatan (> 27 C)
        if status_bahaya and suhu is not None:
            if time.ticks_diff(sekarang, last_scroll_ms) >= INTERVAL_SCROLL_LCD_MS:
                last_scroll_ms = sekarang
                scroll_offset = (scroll_offset + 1) % len(SCROLL_BUFFER)
                tampilkan_lcd(teks_scroll_peringatan(scroll_offset), format_baris_sensor(suhu, kelembaban))

        # 4. Pola bunyi putus-putus buzzer maksimal 3 detik saat peringatan baru aktif
        if status_bahaya and buzzer_warn_active:
            if buzzer_warn_start_ms is None:
                buzzer_warn_start_ms = sekarang
                last_beep_ms = sekarang
                buzzer_state = True
                set_buzzer(True, 2400)
            elif time.ticks_diff(sekarang, buzzer_warn_start_ms) >= BUZZER_WARN_DURATION_MS:
                buzzer_warn_active = False
                buzzer_state = False
                set_buzzer(False, lepas_pwm=True)
                print("[BUZZER] Peringatan suara selesai (3 detik), LED & LCD tetap aktif.")
            elif time.ticks_diff(sekarang, last_beep_ms) >= INTERVAL_BEEP_BUZZER_MS:
                last_beep_ms = sekarang
                buzzer_state = not buzzer_state
                set_buzzer(buzzer_state, 2400)

        # 5. Kirim data berkala ke ThingSpeak (minimal tiap 15+ detik)
        if suhu is not None and (last_ts_ms is None or time.ticks_diff(sekarang, last_ts_ms) >= THINGSPEAK_INTERVAL_MS):
            last_ts_ms = sekarang
            set_buzzer(False)
            kirim_thingspeak(suhu, kelembaban, status_bahaya)

        time.sleep_ms(40)


if __name__ == "__main__":
    main()
