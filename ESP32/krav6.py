from machine import Pin, I2C
from time import sleep, ticks_ms, ticks_diff, ticks_add

led = Pin(25, Pin.OUT)
led.off()

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=100000)
adresse = 0x68

i2c.writeto_mem(adresse, 0x6B, b'\x00')
i2c.writeto_mem(adresse, 0x1C, b'\x00')

def laes_xy():
    data = i2c.readfrom_mem(adresse, 0x3B, 4)

    x = (data[0] << 8) | data[1]
    y = (data[2] << 8) | data[3]

    if x >= 32768:
        x -= 65536

    if y >= 32768:
        y -= 65536

    return x / 16384, y / 16384

print("Hold sensoren stille")

reference_x = 0
reference_y = 0

for i in range(30):
    x, y = laes_xy()
    reference_x += x
    reference_y += y
    sleep(0.05)

reference_x /= 30
reference_y /= 30

print("BREMSYSTEM AKTIVERET")

graense = 1.90
lys_taendt = False
sluk_tid = ticks_ms()

while True:
    x, y = laes_xy()

    ax = x - reference_x
    ay = y - reference_y

    acceleration = -ay

    if acceleration > graense:
        led.on()
        sluk_tid = ticks_add(ticks_ms(), 1000)

        if not lys_taendt:
            print("BEVAEGELSE REGISTRERET")
            print("BREMSELYS TAENDT")
            lys_taendt = True

    elif lys_taendt and ticks_diff(ticks_ms(), sluk_tid) >= 0:
        led.off()
        print("BREMSELYS SLUKKET")
        lys_taendt = False

    sleep(0.03)
