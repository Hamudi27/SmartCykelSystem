from time import sleep
from machine import ADC, Pin
from umqtt.simple import MQTTClient
from lmt87 import LMT87
import esp32
import secrets

pin_lmt87 = 35
pin_pot = 34
broker = "192.168.10.20"

temperature = LMT87(pin_lmt87)
pot = ADC(Pin(pin_pot))
pot.atten(ADC.ATTN_11DB)

client = MQTTClient("smartsafe_esp32", broker, user=secrets.MQTT_USER, password=secrets.MQTT_PASSWORD)
client.connect()
print("Forbundet til MQTT broker", broker)

while True:
    rum = temperature.get_temperature()
    knap = pot.read() / 4095 * 100
    chip = (esp32.raw_temperature() - 32) / 1.8

    client.publish("smartsafe/esp32/rumtemperatur", str(round(rum, 1)))
    client.publish("smartsafe/esp32/drejeknap", str(round(knap)))
    client.publish("smartsafe/esp32/chiptemperatur", str(round(chip, 1)))

    print("Rum:", round(rum, 1), "C  Knap:", round(knap), "%  Chip:", round(chip, 1), "C")
    sleep(10)
