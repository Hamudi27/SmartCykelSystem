from machine import Pin, PWM, SPI, ADC
from gpio_lcd import GpioLcd
from portExp_MCP23S08 import PortExp_MCP23S08
from umqtt.simple import MQTTClient
from time import sleep
import network
import ujson

SSID = "SmartSafe_Cykel"
PASSWORD = "skriv-wifi-kode-her"
TOKEN = "skriv-access-token-her"
SERVER = "mqtt.eu.thingsboard.cloud"

kapacitet = 2000

stroemforbrug = 250

lcd = GpioLcd(
    rs_pin=Pin(27),
    enable_pin=Pin(25),
    d4_pin=Pin(33),
    d5_pin=Pin(32),
    d6_pin=Pin(21),
    d7_pin=Pin(22),
    num_lines=4,
    num_columns=20
)

kontrast = PWM(Pin(23))
kontrast.duty(250)

hspi = SPI(1, 10000000)
portExp = PortExp_MCP23S08(hspi, 15, 0)
portExp.write_register(portExp.IODIR, 0x10)

portExp.gp_set_value(5, 1)
portExp.gp_set_value(2, 1)

adc = ADC(Pin(34))
adc.atten(ADC.ATTN_11DB)
adc.width(ADC.WIDTH_12BIT)

batteri_procent = None

def maal_batteri():
    global batteri_procent

    sum_uv = 0

    for i in range(1000):
        sum_uv += adc.read_uv()
        sleep(0.001)

    gennemsnit = sum_uv / 1000
    volt = gennemsnit / 1000000 * 2 * 1.018

    procent = (volt - 3.2) / (4.2 - 3.2) * 100
    procent = max(0, min(100, procent))

    if batteri_procent is None:
        batteri_procent = procent
    else:
        batteri_procent = batteri_procent * 0.95 + procent * 0.05

    return volt, round(batteri_procent)

def vis_linje(linje, tekst):
    lcd.move_to(0, linje)
    lcd.putstr((tekst + " " * 20)[:20])

wifi = network.WLAN(network.STA_IF)
wifi.active(True)

if not wifi.isconnected():
    wifi.connect(SSID, PASSWORD)

vis_linje(0, "Forbinder WiFi...")

while not wifi.isconnected():
    sleep(1)

print("WiFi forbundet")

client = MQTTClient(
    "SmartSafeKrav7",
    SERVER,
    port=1883,
    user=TOKEN,
    password=""
)

client.connect()
print("ThingsBoard forbundet")

lcd.clear()

while True:

    volt, batteri = maal_batteri()

    resterende = kapacitet * batteri / 100

    resttid = resterende / stroemforbrug

    minutter = round(resttid * 60)
    timer = minutter // 60
    rest_min = minutter % 60

    vis_linje(0, "SmartSafe - Krav 7")
    vis_linje(1, "Batteri: {} %".format(batteri))
    vis_linje(2, "Stroem: {} mA".format(stroemforbrug))
    vis_linje(3, "Resttid: {}t {}min".format(timer, rest_min))

    data = {
        "battery": batteri,
        "voltage": round(volt, 2),
        "current": stroemforbrug,
        "remaining_hours": round(resttid, 2),
        "remaining_minutes": minutter,
        "remaining_time": "{}t {}min".format(timer, rest_min)
    }

    client.publish(
        "v1/devices/me/telemetry",
        ujson.dumps(data)
    )

    print("Batteri:", batteri, "%")
    print("Spaending:", round(volt, 2), "V")
    print("Resttid:", timer, "timer", rest_min, "minutter")
    print("Data sendt til ThingsBoard")

    sleep(5)
