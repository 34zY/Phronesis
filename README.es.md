<div align="center">

<img src="docs/assets/phronesis-banner.webp" alt="Phronesis" width="760">

# Phronesis

**El siguiente script NSE de Nmap que merece la pena lanzar**

![Licencia Apache 2.0](https://img.shields.io/badge/licencia-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Decisión sin conexión](https://img.shields.io/badge/decisi%C3%B3n-sin%20conexi%C3%B3n-8E1C5B)
![Plataformas](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

[English](README.md) · [Français](README.fr.md) · **Español** · [Deutsch](README.de.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[Ficha del modelo en Hugging Face](https://huggingface.co/34zY/Phronesis) · [Documentación de usuario](docs/index.es.md)

<img src="docs/assets/phronesis-suggest.gif" alt="Phronesis ordenando scripts NSE para cada puerto" width="720">

</div>

**Phronesis revisa lo que tu escaneo ya ha encontrado y te dice qué script NSE conviene lanzar a continuación, o `STOP` cuando ya no compensa hacer más ruido.**

Le pasas el estado del escaneo (puertos abiertos, servicios detectados, salida ya recogida) y una lista de scripts candidatos. Te devuelve un identificador de script, o `STOP`. Después, el wrapper muestra el comando Nmap correspondiente, sin ejecutarlo.

## Apoya el proyecto

Una estrella, un like o contarnos cómo lo usas ya ayuda muchísimo.

- ⭐ Dale una estrella en GitHub: [github.com/34zY/Phronesis](https://github.com/34zY/Phronesis)
- ❤️ Dale like a la ficha del modelo: [34zY/Phronesis](https://huggingface.co/34zY/Phronesis)
- 💖 GitHub Sponsors: [github.com/sponsors/34zY](https://github.com/sponsors/34zY)
- ☕ Invítame a un café: [buymeacoffee.com/34zy](https://buymeacoffee.com/34zy)

## Requisitos

| Recurso | Mínimo | Recomendado |
|---|---|---|
| Python | 3.10 | 3.11 |
| CPU | 64 bits, 4 núcleos | 8 núcleos o más |
| RAM | 6 GB (2 GB con el GGUF) | 8 GB |
| Disco | 3 GB | 4 GB con el GGUF |
| GPU | ninguna | opcional |

Medido en una CPU de 8 núcleos: 2,6 GB de RAM con el modelo cargado, 3,6 GB en el pico y una mediana de 0,37 s por puerto. Más detalles en [Instalación](docs/installation.es.md#configuración-mínima).

## Primeros pasos

```powershell
git clone https://github.com/34zY/Phronesis.git
cd Phronesis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install torch
python -m pip install -r requirements.txt
python -m pip install -e .
hf download 34zY/Phronesis --local-dir ship/hf
phronesis --xml examples/quickstart-scan.xml --top 8
```

En Linux o macOS, activa el entorno con `source .venv/bin/activate`.

El último comando lee un XML de demostración y no envía ningún paquete a la red. Muestra el script elegido y el comando Nmap que habría que lanzar.

Los pesos no están en Git. `hf download` los deja en `ship/hf`, que es donde Phronesis los busca por defecto. Si los tienes en otra carpeta, usa `--model-dir`.

## Directamente desde Nmap

```bash
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` hace que Nmap escriba el XML por la salida estándar. Obtienes una línea por puerto. Con `--format jsonl` sale un objeto JSON por decisión; con `--commands`, solo los comandos Nmap.

## Biblioteca NSE incluida

`nse-library/` trae 649 scripts y el `nselib` que necesitan: los 619 scripts oficiales de Nmap 7.992 y aportaciones de la comunidad documentadas. Phronesis usa esta biblioteca por defecto y no busca scripts en ningún otro sitio.

El pool automático incluye scripts oficiales de las categorías `safe`, `default`, `discovery`, `version`, `vuln`, `auth` e `info`, salvo los que además son arriesgados (`intrusive`, `brute`, `dos`, `exploit`, `malware`, `fuzzer`) o `external`. Los scripts oficiales arriesgados requieren `--allow-risky`, los comunitarios `--all-scripts` y los `external` `--allow-external`. Los scripts personales documentados y seguros se incluyen automáticamente en cuanto `--personal-dir` apunta a su carpeta; `--scripts` fuerza cualquier identificador de la lista. Consulta la [biblioteca NSE](docs/guide/bibliotheque-nse.es.md).

## Qué hace

- Lee un XML de Nmap y elige un script por puerto, o `STOP`.
- Acepta el XML por la entrada estándar, así que `nmap ... -oX - objetivo | phronesis` funciona tal cual.
- Puede lanzar él mismo un escaneo `-sV` contra un objetivo autorizado y luego proponer un script.
- Solo ejecuta un script si añades `--run`.
- Lista toda la biblioteca con `phronesis --catalog`.
- Funciona en local, en CPU. El modelo ocupa unos 988 MB en Safetensors o 531 MB en GGUF Q8_0.

## Resultados

171 contextos de laboratorio, con el mismo prompt y la misma configuración para todos los métodos:

| Método | Acierta la mejor acción | Acierto sin contar STOP | Regret medio | STOP | Salidas no válidas |
|---|---:|---:|---:|---:|---:|
| Siempre STOP | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Regla sencilla | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors** | **87,1 %** | **61,4 %** | **0,000056** | **66,7 %** | **0 %** |
| Phronesis GGUF Q8_0 | 25,7 % | 59,6 % | 0,0325 | 10,5 % | 1,2 % |
| Phronesis GGUF Q8_0, esquema JSON | 24,6 % | 59,6 % | 0,0209 | 9,4 % | 0 % |
| Oráculo (techo) | 100 % | 100 % | 0 | 66,7 % | 0 % |

El modelo Safetensors se detiene en los 114 contextos en los que `STOP` es lo correcto y acierta el mejor script exacto en 35 de los otros 57. La fila GGUF sin esquema usa un parser tolerante: con JSON estricto, el 54,4 % de sus respuestas no sirve.

Ojo con estas cifras: el modelo vio estos contextos durante el entrenamiento. En 124 contextos que nunca había visto, el top-1 cae al 0,81 % y no responde `STOP` ni una sola vez. Dicho de otro modo, todavía no generaliza a entornos nuevos. Todo el detalle está en el [benchmark](docs/benchmark.es.md).

## Uso

Analizar un XML que ya tienes:

```bash
phronesis --xml ruta/al/scan.xml --top 8
```

Escanear un objetivo para el que tienes autorización:

```bash
phronesis 10.10.10.5 -p 80,443
```

En Windows, Phronesis usa el Nmap que encuentre en el `PATH` y, si no hay, recurre a WSL. Añade `--run` solo si de verdad quieres ejecutar el script propuesto. La [guía de uso](docs/guide/utilisation.es.md) recoge todas las opciones y formatos de salida.

## Sugerencias ordenadas

`phronesis suggest` ordena varios scripts por puerto y muestra una probabilidad para cada uno, también para tus scripts personales.

```bash
phronesis suggest --xml scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

Estas probabilidades solo valen para estados parecidos al laboratorio de entrenamiento y no están calibradas. Si un puerto tiene más candidatos o un prompt más largo que cualquier caso visto en el entrenamiento, `suggest` te avisa. Las plantillas YAML permiten potenciar, excluir o añadir scripts según el servicio, el producto, el puerto o los hallazgos. Consulta [Sugerencias y plantillas](docs/guide/suggestions.es.md).

## Scripts personales y actualizaciones

```bash
phronesis index --personal ./mis-scripts --output ./mis-scripts/catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir ./mis-scripts
phronesis update-db --check
phronesis update-db --source-dir ./nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
```

Los scripts personales documentados y seguros se incorporan solos desde su carpeta. `update-db` reconstruye la biblioteca en una zona aparte, comprueba cada hash, guarda una copia de la versión anterior y permite volver atrás.

## Formatos del modelo

- Safetensors, unos 988 MB, el que usan `phronesis` y `nmap_select.py`.
- GGUF Q8_0, unos 531 MB, para `llama.cpp` con `--jinja`.

El GGUF a veces envuelve su respuesta en bloques de código Markdown, así que conviene un parser tolerante y probarlo con tus propios datos. Un `json_schema` que limite `action` a los candidatos y a `STOP` deja las salidas no válidas en el 0 % en el test, aunque no mejora sus decisiones.

## Documentación

- [Inicio](docs/index.es.md)
- [Instalación](docs/installation.es.md)
- [Primeros pasos](docs/quickstart.es.md)
- [El modelo](docs/modele.es.md)
- [Benchmark](docs/benchmark.es.md)
- [Biblioteca NSE](docs/guide/bibliotheque-nse.es.md)
- [Sugerencias y plantillas](docs/guide/suggestions.es.md)
- [Uso](docs/guide/utilisation.es.md)
- [Cómo funciona](docs/guide/architecture.es.md)
- [Seguridad](docs/guide/securite.es.md)
- [Despliegue](docs/guide/deploiement.es.md)
- [Licencia y enlaces](docs/guide/references.es.md)

## Limitaciones

- Una sugerencia no significa que el objetivo o el alcance estén autorizados.
- El benchmark sale de un laboratorio controlado, no de auditorías reales.
- `--run` ejecuta de verdad los scripts propuestos. Revisa antes el comando, el script y el objetivo.
- Un script NSE personal es código ejecutable que aportas tú.

## Licencia

El proyecto y el modelo se publican bajo licencia Apache 2.0. Consulta `LICENSE`.
