from machine import Pin, PWM, SoftI2C, SPI
from time import sleep, ticks_ms, ticks_diff
from portExp_MCP23S08 import PortExp_MCP23S08
from umqtt.simple import MQTTClient
import network
import struct
import ujson

SSID = "SmartSafe_Cykel"
PASSWORD = "skriv-wifi-kode-her"
TOKEN = "skriv-access-token-her"

SERVER = "mqtt.eu.thingsboard.cloud"

i2c = SoftI2C(sda=Pin(19), scl=Pin(18), freq=100000)
i2c.writeto_mem(104, 0x6B, b'\x00')

led = Pin(26, Pin.OUT)
led.off()

buzzer = PWM(Pin(27), freq=2700, duty=0)

hspi = SPI(1, 10000000)
portExp = PortExp_MCP23S08(hspi, 15, 0)
portExp.write_register(portExp.IODIR, 0x10)

portExp.gp_set_value(6, 1)
portExp.gp_set_value(2, 1)
portExp.gp_set_value(3, 0)

aktiveret = False
alarm = False
alarm_start = 0

def bevaegelse():
    data = i2c.readfrom_mem(104, 0x3B, 6)
    return struct.unpack(">hhh", data)

x0, y0, z0 = bevaegelse()

wifi = network.WLAN(network.STA_IF)

wifi.active(False)
sleep(2)

wifi.active(True)
sleep(2)

wifi.disconnect()
sleep(2)

print("Forbinder til WiFi...")

wifi.connect(SSID, PASSWORD)

for i in range(30):
    if wifi.isconnected():
        break
    sleep(1)

if not wifi.isconnected():
    raise RuntimeError("Kunne ikke forbinde til WiFi")

print("WiFi forbundet")
print(wifi.ifconfig())

client = MQTTClient(
    "IDkrav9",
    SERVER,
    port=1883,
    user=TOKEN,
    password=""
)

def send_status():
    if alarm:
        status = "ALARM!"
    elif aktiveret:
        status = "Alarm aktiveret"
    else:
        status = "Alarm deaktiveret"

    data = {
        "alarmAktiveret": aktiveret,
        "alarmUdlost": alarm,
        "alarmStatus": status
    }

    client.publish(
        b"v1/devices/me/telemetry",
        ujson.dumps(data).encode()
    )

def modtag(topic, msg):
    global aktiveret, alarm, x0, y0, z0

    data = ujson.loads(msg)
    metode = data.get("method")

    if metode == "setValue":
        aktiveret = data.get("params") == True
        alarm = False

        buzzer.duty(0)
        led.off()

        x0, y0, z0 = bevaegelse()

        send_status()
        print("Alarm aktiveret:", aktiveret)

    if metode in ("setValue", "getValue"):
        svar = topic.replace(b"request", b"response")

        client.publish(
            svar,
            ujson.dumps(aktiveret).encode()
        )

client.set_callback(modtag)
client.connect()
client.subscribe(b"v1/devices/me/rpc/request/+")

print("ThingsBoard forbundet")
buzzer.freq(2700)
buzzer.duty(512)
sleep(3)
buzzer.duty(0)
print("Alarm deaktiveret")

send_status()

sidste_status = ticks_ms()

try:
    while True:
        client.check_msg()
        nu = ticks_ms()

        if aktiveret:
            x, y, z = bevaegelse()

            forskel = (
                abs(x-x0) +
                abs(y-y0) +
                abs(z-z0)
            )

            if forskel > 2500 and not alarm:
                alarm = True
                alarm_start = nu

                buzzer.freq(2700)
                buzzer.duty(512)

                print("ALARM! Bevaegelse registreret")
                send_status()

            if alarm:
                tid = ticks_diff(nu, alarm_start)

                led.value((tid // 250) % 2 == 0)

                if tid >= 10000:
                    alarm = False
                    buzzer.duty(0)
                    led.off()
                    send_status()

        if ticks_diff(nu, sidste_status) >= 5000:
            send_status()
            sidste_status = nu

        sleep(0.05)

finally:
    buzzer.duty(0)
    led.off()
