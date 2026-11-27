# Uso

## Análisis sin conexión

A partir de un XML de Nmap existente:

```powershell
phronesis --xml .\scan.xml --top 8
```

Con el XML no hace falta ejecutar Nmap para el análisis. El modelo y la biblioteca NSE siguen siendo necesarios.

## Pipe desde Nmap

```powershell
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` es obligatorio: Nmap tiene que escribir el XML en stdout. `phronesis` lee ese XML y muestra una línea por puerto. El pipe también funciona con `--xml -`.

En PowerShell 5.1, el pipe puede volver a codificar el XML. Si te aparece el error, usa `cmd /c` o ejecuta el pipe en WSL.

## Escaneo en laboratorio

```powershell
phronesis 192.0.2.10 -p 80,443
```

El ejemplo usa una dirección reservada para documentación. En tu laboratorio, cámbiala por un objetivo cuyo alcance controles.

El wrapper lanza un reconocimiento `-sV` y después propone un script por puerto. `--run` ejecuta los scripts propuestos. Revisa el comando, el script y el objetivo antes de usarlo.

## Formatos de salida

- Por defecto, una línea por puerto: `host:port/tcp [service] script`.
- `--format jsonl` o `-json`: un objeto JSON por decisión.
- `--commands`: solo los comandos de Nmap.
- `--table`: tabla legible en la terminal.
- `--silent`: oculta los mensajes `[INF]` y mantiene los resultados y los errores.

Ejemplos:

```powershell
phronesis --xml scan.xml --format jsonl
phronesis --xml scan.xml --table
nmap -Pn -sV -oX - 10.10.10.5 | phronesis --commands
```

Los mensajes `[INF]`, `[WRN]` y `[ERR]` van a stderr. Los resultados van a stdout, así que puedes redirigirlos o parsearlos.

Ejemplo de salida por defecto:

```text
192.0.2.10:80/tcp [http] http-title
192.0.2.10:443/tcp [https] STOP
```

`STOP` significa que ningún script del pool compensa su coste para ese puerto.

## Códigos de salida

| Código | Significado |
|---:|---|
| 0 | Éxito |
| 1 | Error, por ejemplo modelo no encontrado o fallo de ejecución |
| 2 | Argumento no válido, XML ilegible o entrada estándar vacía |

## Opciones útiles

| Opción | Efecto |
|---|---|
| `--xml FICHIER` | Analiza un XML existente, o `-` para stdin |
| `-p PORTS` | Limita los puertos del reconocimiento básico |
| `--top N` | Limita el número de candidatos enviados al modelo |
| `--scripts LISTE` | Fuerza una lista de candidatos |
| `--allow-risky` | Permite los scripts oficiales intrusive, brute, dos, exploit, malware y fuzzer |
| `--all-scripts` | Añade los scripts seguros de la comunidad al pool automático |
| `--allow-external` | Permite los scripts que contactan con un tercero |
| `--method` | Motor del modo de una acción: `sequence` o `generative`. `suggest` siempre usa `sequence` |
| `--no-templates` | Ignora todas las plantillas de sugerencias |
| `--datadir DOSSIER` | Usa otra raíz de biblioteca NSE |
| `--model-dir DOSSIER` | Indica otra carpeta de modelo |
| `--device cpu|cuda:0` | Elige el hardware de inferencia |
| `--timeout SECONDES` | Timeout de los comandos de Nmap |
| `--run` | Ejecuta los scripts propuestos |
| `-o FICHIER` | Escribe los resultados en un archivo |
| `-nc` | Desactiva los colores |
| `-v` | Muestra los comandos y los detalles |

## Elección de candidatos

`--top` limita el número de candidatos enviados al modelo. `--scripts` fuerza una lista concreta. Sin ninguna de las dos opciones, el wrapper construye una lista a partir del servicio y del puerto.

El pool automático solo contiene scripts oficiales cuyas categorías incluyan `safe`, `default`, `discovery`, `version`, `vuln`, `auth` o `info`. Los scripts peligrosos requieren `--allow-risky`; los de la comunidad, `--all-scripts`; los externos, `--allow-external`. Un script personal documentado y seguro se añade automáticamente en cuanto `--personal-dir` apunta a su carpeta. `--scripts` fuerza una lista concreta sin aplicar estos filtros. Consulta la [biblioteca NSE](bibliotheque-nse.md).

## Scripts personales

Una carpeta personal se activa con `--personal-dir`, o con `personal_dir` en un perfil; eso es lo que activa la inclusión automática de los scripts documentados y seguros. La variable `NSE_PERSONAL` solo sirve para localizar un script pasado con `--scripts`. Phronesis usa el Nmap que haya en el PATH; en Windows, si Nmap no está instalado de forma nativa, pasa por WSL, así que usa rutas visibles desde WSL.

Los scripts personales se tienen en cuenta a partir de su descripción. Revisa su contenido antes de ejecutar nada: son programas ejecutables, no simples datos.
