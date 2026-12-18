# Smart Cykel System (SmartSafe)

1. semester, klasse 1.B – Hayder Alsharefi, Omar Badawey, Yacqub Warsame og Mohammad Al Basri.

## ESP32 / Educaboard

| Fil | Hvad den gør | Krav |
|---|---|---|
| main.py | Starter kodelåsen, når Educaboardet tændes | ID 16, ID 17 |
| kodelaas_tb.py | Kodelås med knapperne, viser koden på displayet og sender status og advarsler til ThingsBoard | ID 16, ID 17 |
| smartsafe_ha.py | Sender rumtemperatur, drejeknap og chip-temperatur til Home Assistant med MQTT | ID 13 |
| batteri.py | Måler batteriets procent og resttid med INA219 | ID 1 |
| secrets_eksempel.py | Eksempel på secrets.py. Omdøb til secrets.py og skriv jeres egne koder | – |

Bibliotekerne uthingsboard, lmt87, gpio_lcd, ina219_lib og umqtt.simple er fra undervisningen og skal ligge på ESP32'en.

secrets.py med rigtige koder og access token er ikke lagt op.
