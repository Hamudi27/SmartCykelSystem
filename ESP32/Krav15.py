from machine import Pin, ADC
from time import sleep

lyssensor = ADC(Pin(34))
led = Pin(26, Pin.OUT)

while True:
    lys = lyssensor.read()
    print(lys)

    if lys < 2900:
        led.value(1)
    else:
        led.value(0)

    sleep(0.5)
