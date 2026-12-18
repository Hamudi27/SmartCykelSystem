from machine import Pin, PWM
from gpio_lcd import GpioLcd
from uthingsboard.client import TBDeviceMqttClient
from time import sleep
import secrets
import json

lcd = GpioLcd(rs_pin=Pin(27), enable_pin=Pin(25),
              d4_pin=Pin(33), d5_pin=Pin(32),
              d6_pin=Pin(21), d7_pin=Pin(22),
              num_lines=4, num_columns=20)

led = Pin(26, Pin.OUT)
relae = Pin(13, Pin.OUT)
buzzer = PWM(Pin(19))
buzzer.freq(2000)
buzzer.duty(0)

startkode = "1234"

led.value(1)
relae.value(1)
lcd.clear()
lcd.putstr("Cyklen er laast")

def handler(req_id, method, params):
    if method == "sendCommand":
        kode = str(params.get("command", "")).strip()

        if kode == startkode:
            led.value(0)
            relae.value(0)
            buzzer.duty(0)
            lcd.clear()
            lcd.putstr("Cyklen er laast op")

            client.send_telemetry({
                "laast": False,
                "alarm": False
            })

            svar = "Cyklen er laast op"

        else:
            led.value(1)
            relae.value(1)
            lcd.clear()
            lcd.putstr("Forkert kode")
            lcd.move_to(0, 1)
            lcd.putstr("Cyklen er laast")

            client.send_telemetry({
                "laast": True,
                "alarm": True
            })

            buzzer.duty(512)
            sleep(3)
            buzzer.duty(0)

            svar = "Forkert kode"

        client.send_rpc_reply(req_id, json.dumps(svar))
        print(svar)

client = TBDeviceMqttClient(
    secrets.SERVER_IP_ADDRESS,
    access_token=secrets.ACCESS_TOKEN
)

client.connect()
client.set_server_side_rpc_request_handler(handler)
client.send_telemetry({"laast": True, "alarm": False})

print("Klar til RPC")

while True:
    client.check_msg()
    sleep(0.1)
