from machine import Pin, I2C, UART
import network
import time
import json

try:
    import requests
except ImportError:
    import urequests as requests

ssid = "SmartSafe_Cykel"
password = "skriv-wifi-kode-her"
token = "skriv-access-token-her"

url = (
    "https://eu.thingsboard.cloud/api/v1/"
    + token + "/telemetry"
)

wifi = network.WLAN(network.STA_IF)
wifi.active(True)

def forbind_wifi():
    if wifi.isconnected():
        return True

    print("Forbinder til Wi-Fi...")

    try:
        wifi.connect(ssid, password)
    except OSError:
        pass

    for i in range(20):
        if wifi.isconnected():
            print("Wi-Fi FORBUNDET!")
            return True
        time.sleep(1)

    print("Wi-Fi ikke forbundet")
    return False

forbind_wifi()

i2c = I2C(
    0,
    scl=Pin(22),
    sda=Pin(21),
    freq=100000
)

adresse = 0x68

if adresse not in i2c.scan():
    raise Exception("MPU6050 ikke fundet")

i2c.writeto_mem(adresse, 0x6B, b'\x00')
i2c.writeto_mem(adresse, 0x1C, b'\x00')

def laes_acceleration():
    data = i2c.readfrom_mem(
        adresse, 0x3B, 6
    )

    akser = []

    for i in (0, 2, 4):
        tal = (data[i] << 8) | data[i + 1]

        if tal >= 32768:
            tal -= 65536

        akser.append(tal / 16384)

    return akser

gps = UART(
    2,
    baudrate=9600,
    rx=Pin(16)
)

def koordinat(vaerdi, retning):
    tal = float(vaerdi)
    grader = int(tal // 100)
    minutter = tal - grader * 100

    resultat = grader + minutter / 60

    if retning in ("S", "W"):
        resultat = -resultat

    return round(resultat, 6)

position = None
gps_tid = None

def laes_gps():
    global position, gps_tid

    if not gps.any():
        return

    data = gps.readline()

    if not data:
        return

    tekst = "".join(chr(b) for b in data if 32 <= b <= 126).strip()

    if not tekst.startswith(("$GPRMC", "$GNRMC")):
        return

    dele = tekst.split(",")

    if len(dele) < 7:
        return

    if dele[2] != "A":
        return

    try:
        bredde = koordinat(
            dele[3], dele[4]
        )
        laengde = koordinat(
            dele[5], dele[6]
        )

        position = {
            "latitude": bredde,
            "longitude": laengde
        }

        gps_tid = time.ticks_ms()

    except (ValueError, IndexError):
        pass

PARKERING_SEK = 180
GRAENSE = 0.25

print("Hold cyklen stille under start")

reference = [0, 0, 0]

for i in range(30):
    maal = laes_acceleration()

    for j in range(3):
        reference[j] += maal[j]

    time.sleep(0.05)

reference = [
    vaerdi / 30 for vaerdi in reference
]

sidste_bevaegelse = time.ticks_ms()
sidste_send = None

overvaagning = False
alarm = False
bevaegelse_taeller = 0

print("CYKELSYSTEM STARTET")
print("Venter paa 3 minutters stilstand")

while True:

    laes_gps()

    nu = time.ticks_ms()

    maal = laes_acceleration()

    forskel = max(
        abs(maal[i] - reference[i])
        for i in range(3)
    )

    for i in range(3):
        reference[i] = (
            0.92 * reference[i]
            + 0.08 * maal[i]
        )

    if forskel > GRAENSE:
        bevaegelse_taeller += 1
    else:
        bevaegelse_taeller = 0

    bevaegelse = bevaegelse_taeller >= 2

    if not overvaagning:

        if bevaegelse:
            sidste_bevaegelse = nu

        stille_tid = time.ticks_diff(
            nu, sidste_bevaegelse
        ) / 1000

        if stille_tid >= PARKERING_SEK:
            overvaagning = True

            print(
                "TYVERIOVERVAAGNING AKTIVERET!"
            )

    elif bevaegelse and not alarm:

        alarm = True

        print("BEVAEGELSE REGISTRERET!")
        print("ADVARSEL: MULIGT CYKELTYVERI!")
        print("GPS-OVERVAAGNING STARTET")

    if alarm:

        skal_sende = (
            sidste_send is None
            or time.ticks_diff(
                nu, sidste_send
            ) >= 10000
        )

        if skal_sende:

            sidste_send = nu

            payload = {
                "tyverialarm": True
            }

            if (
                position is not None
                and gps_tid is not None
                and time.ticks_diff(
                    nu, gps_tid
                ) < 60000
            ):
                payload.update(position)

                print(
                    "GPS:",
                    position["latitude"],
                    position["longitude"]
                )
            else:
                print(
                    "Venter paa GPS-position"
                )

            if forbind_wifi():

                try:
                    svar = requests.post(
                        url,
                        data=json.dumps(payload),
                        headers={
                            "Content-Type":
                            "application/json"
                        }
                    )

                    print(
                        "ThingsBoard status:",
                        svar.status_code
                    )

                    svar.close()

                except Exception as fejl:
                    print("Sendefejl:", fejl)

    time.sleep(0.1)
