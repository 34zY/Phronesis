# Cómo funciona

## El recorrido de una decisión

1. El wrapper lee un XML de Nmap existente, o lanza un reconocimiento básico si le pasas un objetivo.
2. Extrae los puertos abiertos, los servicios identificados, los resultados ya recogidos y los scripts candidatos de `nse-library/`.
3. Envía al modelo el estado conocido y la lista de candidatos.
4. Comprueba que la respuesta es un identificador de la lista, o `STOP`.
5. Muestra el comando de Nmap correspondiente. Solo lo ejecuta si está `--run`.

El modelo elige una acción entre los candidatos. No elige el objetivo, la autorización ni el nivel de riesgo. Devuelve **una decisión por puerto**, no una clasificación de toda la biblioteca. La lista completa de scripts está disponible con `phronesis --catalog`.

## Entrada del modelo

El mensaje tiene tres partes:

- `state`: el host, el puerto, el servicio, los hallazgos conocidos y los inciertos.
- `candidates`: los scripts propuestos, con su identificador y su descripción.
- `stop`: la acción especial que se elige cuando ninguna acción compensa su coste.

La respuesta esperada es un único objeto JSON, por ejemplo `{"action":"ssl-cert"}` o `{"action":"STOP"}`.

## Papel del wrapper

`nmap_select.py` prepara los candidatos, llama al modelo, valida la respuesta y construye el comando de Nmap. Se queda con la decisión de ejecutar, el alcance y las salvaguardas sobre objetivos e identificadores.

El modelo no lanza ningún escaneo y no tiene acceso a la red.
