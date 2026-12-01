# Demostraciones

## Reproducir un escaneo sin conexión

Pasa un XML conocido y observa la propuesta. Esta demostración es reproducible y no envía tráfico de red.

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

El archivo `examples/quickstart-scan.xml` usa una dirección reservada para documentación.

## Probar un script personal

Añade un script NSE documentado a `NSE_PERSONAL` y fuérzalo como candidato:

```powershell
phronesis --xml scan.xml --scripts mon-script,http-title
```

El modelo recibe la descripción del script. Comprueba que elige un candidato pertinente, o `STOP` si el script no aporta nada en este estado.

## Escanear un laboratorio

```powershell
phronesis 192.0.2.10 -p 80,443
```

Sustituye la dirección por un objetivo de laboratorio autorizado. Añade `--run` solo si quieres ejecutar el script propuesto.

## Ten en cuenta

- El modelo propone, Nmap ejecuta.
- Una propuesta puede ser errónea o poco útil. Una respuesta `STOP` también es un resultado normal.
- El objetivo y cada script que ejecutes deben estar dentro del alcance autorizado.
- El benchmark se hizo en un laboratorio controlado. No garantiza el mismo resultado sobre un objetivo real.
