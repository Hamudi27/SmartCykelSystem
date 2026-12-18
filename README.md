# Smart Cykel System (SmartSafe)

1. semester, klasse 1.B – Hayder Alsharefi, Omar Badawey, Yacqub Warsame og Mohammad Al Basri.

Koden i mappen ESP32 er hentet direkte fra vores ESP32'ere / Educaboard.

| Fil | Hvad den gør |
|---|---|
| krav1_2_3.py | Viser hastighed, retning, længde- og breddegrad, batteri og temperatur på displayet og sender det til ThingsBoard |
| krav4.py | Tyverialarm: når cyklen er parkeret og bliver flyttet, sendes alarm og GPS-position til ThingsBoard |
| krav6.py | Bremselys: LED'en tænder via transistoren, når MPU6050 måler en opbremsning |
| krav7.py | Måler batteriet og viser procent og resttid på displayet og ThingsBoard |
| krav8.py | Grøn energi: drejeknappen styrer LED og opladning |
| krav9.py | Tyverialarm med MPU6050, buzzer og ThingsBoard |
| krav13.py | Sender rumtemperatur, drejeknap og chip-temperatur til Home Assistant med MQTT |
| krav15.py | Lyssensor, der tænder LED'en, når det bliver mørkt |
| krav16.py | Kodelås via ThingsBoard |
| krav17.py | Kodelås med knapperne, viser koden på displayet og sender advarsler til ThingsBoard |

Bibliotekerne gpio_lcd, lmt87, portExp_MCP23S08, uthingsboard og umqtt.simple er fra undervisningen og skal ligge på ESP32'en.

WiFi-kode og access tokens er fjernet. Filen secrets.py er ikke lagt op.
