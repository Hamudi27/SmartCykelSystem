from machine import I2C
from ina219_lib import INA219

kapacitet_mah = 1800
i2c = I2C(0)
har_ina219 = 0x40 in i2c.scan()
if har_ina219:
    ina219 = INA219(i2c, 0x40)

stroem_sum = 0
maalinger = 0

def maal_procent():
    if not har_ina219:
        return 0
    u_bat = ina219.get_bus_voltage()
    procent = 83.333 * u_bat - 250
    if procent > 100:
        procent = 100
    if procent < 0:
        procent = 0
    return procent

def maal_resttid(procent):
    global stroem_sum, maalinger
    if not har_ina219:
        return 0
    stroem_sum += ina219.get_current()
    maalinger += 1
    gennemsnit = stroem_sum / maalinger
    if gennemsnit <= 0:
        return 0
    return procent / 100 * kapacitet_mah / gennemsnit
