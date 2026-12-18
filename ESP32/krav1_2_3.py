from machine import UART, Pin, PWM, SPI, ADC
from time import sleep, ticks_ms, ticks_diff
from lmt87 import LMT87
from umqtt.simple import MQTTClient
from gpio_lcd import GpioLcd
from portExp_MCP23S08 import PortExp_MCP23S08
import network
import ujson

SSID = "SmartSafe_Cykel"
PASSWORD = "skriv-wifi-kode-her"
TOKEN = "skriv-access-token-her"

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
portExp.gp_set_value(3, 0)

led = Pin(26, Pin.OUT)
led.off()

temperature = LMT87(35)
temperature.calibrate(25.2, 2659, 24.2, 2697)

gps = UART(
    2,
    baudrate=9600,
    tx=Pin(17),
    rx=Pin(16)
)

adc = ADC(Pin(34))
adc.atten(ADC.ATTN_11DB)
adc.width(ADC.WIDTH_12BIT)


startvolt = None
batteri_procent = 100.0

def maal_batteri():
    global startvolt, batteri_procent

    sum_uv = 0

    for i in range(1000):
        sum_uv += adc.read_uv()
        sleep(0.001)

    gennemsnit = sum_uv / 1000
    volt = gennemsnit / 1000000 * 2 * 1.018

    if startvolt is None:
        startvolt = volt

    procent = (volt - 3.2) / (startvolt - 3.2) * 100
    procent = max(0, min(100, procent))

    batteri_procent = batteri_procent * 0.95 + procent * 0.05

    return round(batteri_procent)


def vis_linje(linje, tekst):
    lcd.move_to(0, linje)
    lcd.putstr((tekst + " " * 20)[:20])


def vis_lcd(fart, retning, bredde, laengde, batteri, temp):

    vis_linje(0, "Hast: {:.1f}m/s R:{}".format(
        fart / 3.6, retning))

    vis_linje(1, "Laengde: {:.5f}".format(laengde))

    vis_linje(2, "Bredde:  {:.5f}".format(bredde))

    vis_linje(3, "Bat:{}% Temp:{:.1f}C".format(
        batteri, temp))


def koordinat(data, retning):

    tal = float(data)
    grader = int(tal / 100)
    minutter = tal - grader * 100

    resultat = grader + minutter / 60

    if retning == "S" or retning == "W":
        resultat = -resultat

    return resultat


lcd.clear()
vis_linje(0, "Forbinder til WiFi")

wifi = network.WLAN(network.STA_IF)
wifi.active(True)

if not wifi.isconnected():
    wifi.connect(SSID, PASSWORD)

print("Forbinder til WiFi...")

while not wifi.isconnected():
    sleep(1)

print("WiFi forbundet")

vis_linje(0, "Forbinder til TB")

client = MQTTClient(
    "SmartSafeGPS",
    "mqtt.eu.thingsboard.cloud",
    port=1883,
    user=TOKEN,
    password=""
)

client.connect()

print("ThingsBoard forbundet")

lcd.clear()
vis_linje(0, "Venter paa GPS...")

buffer = b""
sidste_send = ticks_ms()
sidste_lcd = ticks_ms()

gps_klar = False

while True:

    if not gps_klar:

        if ticks_diff(ticks_ms(), sidste_lcd) >= 5000:

            batteri = maal_batteri()
            temp = temperature.get_temperature(8)

            vis_linje(0, "Venter paa GPS...")
            vis_linje(1, "")
            vis_linje(2, "")
            vis_linje(3, "Bat:{}% Temp:{:.1f}C".format(
                batteri, temp))

            sidste_lcd = ticks_ms()

    if gps.any():

        data = gps.read()

        if data:
            buffer += data

        while b"\n" in buffer:

            linje, buffer = buffer.split(b"\n", 1)

            try:

                tekst = linje.decode().strip()

                if tekst.startswith("$GPRMC"):

                    dele = tekst.split(",")

                    if len(dele) >= 10 and dele[2] == "A":

                        if ticks_diff(ticks_ms(), sidste_send) >= 5000:

                            gps_klar = True

                            bredde = koordinat(dele[3], dele[4])

                            laengde = koordinat(dele[5], dele[6])

                            hastighed = float(dele[7] or "0") * 1.852

                            temp = temperature.get_temperature(8)

                            batteri = maal_batteri()

                            if dele[8]:
                                retning = round(float(dele[8])) % 360
                            else:
                                retning = "--"

                            vis_lcd(
                                hastighed,
                                retning,
                                bredde,
                                laengde,
                                batteri,
                                temp
                            )

                            data = {
                                "temperature": round(temp, 1),
                                "latitude": bredde,
                                "longitude": laengde,
                                "speed": round(hastighed, 2),
                                "battery": batteri
                            }

                            if dele[8]:
                                data["direction"] = float(dele[8])

                            client.publish(
                                "v1/devices/me/telemetry",
                                ujson.dumps(data)
                            )

                            print("Data sendt:", data)

                            sidste_send = ticks_ms()

                    else:

                        gps_klar = False

                        print("Venter paa GPS-position")

            except (ValueError, IndexError, UnicodeError):
                pass

    sleep(0.01)
