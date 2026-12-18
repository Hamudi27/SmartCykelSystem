from time import sleep, ticks_ms, ticks_diff
from machine import Pin, PWM
import network
from uthingsboard.client import TBDeviceMqttClient
from gpio_lcd import GpioLcd
from lmt87 import LMT87
import secrets

pb1 = Pin(4, Pin.IN)
pb2 = Pin(0, Pin.IN)
laas = Pin(26, Pin.OUT)
temperature = LMT87(35)

lcd = GpioLcd(rs_pin=Pin(27), enable_pin=Pin(25), d4_pin=Pin(33), d5_pin=Pin(32),
              d6_pin=Pin(21), d7_pin=Pin(22), num_lines=4, num_columns=20)
lcd_contrast = PWM(Pin(23))
lcd_contrast.freq(440)
lcd_contrast.duty(250)

kode = [1, 2, 2, 1]
indtastet = []

def vis(linje2="", linje3="", linje4=""):
    lcd.clear()
    lcd.move_to(0, 0)
    lcd.putstr("SmartSafe kodelaas")
    lcd.move_to(0, 1)
    lcd.putstr(linje2)
    lcd.move_to(0, 2)
    lcd.putstr(linje3)
    lcd.move_to(0, 3)
    lcd.putstr(linje4)

def kode_tekst():
    return " ".join(str(t) for t in indtastet)

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
if not wlan.isconnected():
    wlan.connect(secrets.SSID, secrets.PASSWORD)
sekunder = 0
while not wlan.isconnected():
    vis("WiFi: venter...", str(sekunder) + " sek")
    sleep(1)
    sekunder += 1
    if sekunder % 20 == 0:
        wlan.disconnect()
        wlan.connect(secrets.SSID, secrets.PASSWORD)
print("WiFi OK", wlan.ifconfig()[0])
vis("WiFi OK", wlan.ifconfig()[0], "Forbinder til TB...")

client = TBDeviceMqttClient(secrets.SERVER_IP_ADDRESS, access_token=secrets.ACCESS_TOKEN)
while True:
    try:
        client.connect()
        break
    except Exception as e:
        print("ThingsBoard fejl:", e)
        vis("ThingsBoard fejl", str(e)[:20], "Proever igen...")
        sleep(5)
print("Forbundet til ThingsBoard")

laas.off()
client.send_telemetry({"laast": True, "forkert_kode": 0, "advarsel": "Ingen"})
vis("Indtast kode:")
sidste = ticks_ms()

while True:
    if pb1.value() == 0:
        indtastet.append(1)
        print("Tryk: 1")
        vis("Indtast kode:", kode_tekst())
        while pb1.value() == 0:
            sleep(0.05)
    if pb2.value() == 0:
        indtastet.append(2)
        print("Tryk: 2")
        vis("Indtast kode:", kode_tekst())
        while pb2.value() == 0:
            sleep(0.05)

    if len(indtastet) == 4:
        if indtastet == kode:
            print("Rigtig kode - laasen er aaben")
            vis("Kode: " + kode_tekst(), "RIGTIG KODE", "Laasen er aaben")
            laas.on()
            client.send_telemetry({"laast": False, "forkert_kode": 0, "advarsel": "Ingen"})
            sleep(5)
            laas.off()
            client.send_telemetry({"laast": True})
            print("Laasen er laast igen")
        else:
            print("FORKERT KODE - advarsel sendt til ThingsBoard")
            vis("Kode: " + kode_tekst(), "FORKERT KODE!", "Advarsel sendt")
            client.send_telemetry({"laast": True, "forkert_kode": 1, "advarsel": "Forkert kode tastet"})
            sleep(3)
            client.send_telemetry({"forkert_kode": 0})
        indtastet = []
        vis("Indtast kode:")

    if ticks_diff(ticks_ms(), sidste) > 10000:
        temp = round(temperature.get_temperature(), 1)
        client.send_telemetry({"temperatur": temp})
        print("Temperatur sendt:", temp)
        sidste = ticks_ms()

    sleep(0.05)
