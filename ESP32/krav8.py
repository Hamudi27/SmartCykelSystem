from machine import Pin, PWM, SPI, ADC
from time import sleep
from gpio_lcd import GpioLcd
from portExp_MCP23S08 import PortExp_MCP23S08

kontrast = PWM(Pin(23))
kontrast.duty(250)

hspi = SPI(1, 10000000)
portExp = PortExp_MCP23S08(hspi, 15, 0)
portExp.write_register(portExp.IODIR, 0x10)
portExp.gp_set_value(5, 1)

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

pot = ADC(Pin(34))
pot.width(ADC.WIDTH_12BIT)
pot.atten(ADC.ATTN_11DB)

led = Pin(26, Pin.OUT)
led.off()

portExp.gp_set_value(2, 1)
portExp.gp_set_value(3, 0)
portExp.gp_set_value(7, 0)

while True:
    energi = int(pot.read() * 100 / 4095)

    lcd.clear()
    lcd.putstr("Groen energi: " + str(energi) + "%\n")

    if energi < 25:
        led.on()
        portExp.gp_set_value(2, 1)
        portExp.gp_set_value(3, 0)
        portExp.gp_set_value(7, 0)

        lcd.putstr("Opladning FRA")

    elif energi < 70:
        led.off()
        portExp.gp_set_value(2, 0)
        portExp.gp_set_value(3, 0)
        portExp.gp_set_value(7, 0)

        lcd.putstr("Opladning FRA")

    else:
        led.off()
        portExp.gp_set_value(2, 1)
        portExp.gp_set_value(3, 1)
        portExp.gp_set_value(7, 1)

        lcd.putstr("Opladning TIL")

    sleep(0.5)
