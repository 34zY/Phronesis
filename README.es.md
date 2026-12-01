<div align="center">

<img src="website/assets/phronesis-banner.webp" alt="Phronesis" width="760">
<br>

<img src="website/assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">

<p align="center">
  <a href="https://phronesis.34zy.red/"><img src="https://img.shields.io/badge/Documentation-phronesis.34zy.red-00E08A?style=for-the-badge&logo=mkdocs&logoColor=black" alt="Documentation"></a>
</p>

# Phronesis

**El siguiente script NSE de Nmap que merece la pena lanzar**

![Licencia Apache 2.0](https://img.shields.io/badge/licencia-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Decisión sin conexión](https://img.shields.io/badge/decisi%C3%B3n-sin%20conexi%C3%B3n-8E1C5B)
![Plataformas](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

[English](README.md) · [Français](README.fr.md) · **Español** · [Deutsch](README.de.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

[Ficha del modelo en Hugging Face](https://huggingface.co/34zY/Phronesis) · [Documentación de usuario](https://phronesis.34zy.red/es/)

<img src="website/assets/phronesis-suggest.gif" alt="Phronesis ordenando scripts NSE para cada puerto" width="720">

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

Medido en una CPU de 8 núcleos: 2,3 GB de RAM con el modelo cargado, 3,2 GB en el pico y una mediana de 1,7 a 2,6 s por puerto (3 a 5 candidatos). Más detalles en [Instalación](https://phronesis.34zy.red/es/installation/#configuración-mínima).

## Quickstart

On Linux, install the CPU build of PyTorch first. The default Linux wheel pulls several GB of CUDA libraries:

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install phronesis-nse
```

On Windows and macOS, `python -m pip install phronesis-nse` is enough.

```bash
phronesis doctor                      # checks Python, PyTorch, weights, Nmap and the NSE library
phronesis --xml scan.xml --top 8      # any Nmap XML, e.g. from: nmap -oX scan.xml -sV <target>
```

The first run downloads the model weights (about 1 GB) from Hugging Face, checks their SHA-256 and keeps them in your user cache: `%LOCALAPPDATA%\phronesis\model` on Windows, `~/.cache/phronesis/model` elsewhere. Set `PHRONESIS_MODEL_DIR` to use a folder you already have. `phronesis doctor` never downloads anything.

Once the weights are cached, Phronesis sends no traffic and runs nothing by itself. It prints the Nmap command for the script it picks. Nmap is only needed for live scans:

| OS | Nmap |
|---|---|
| Windows | `winget install --id Insecure.Nmap --exact`, or Nmap inside WSL |
| macOS | `brew install nmap` |
| Debian, Ubuntu | `sudo apt install nmap` |
| Fedora | `sudo dnf install nmap` |
| Arch | `sudo pacman -S nmap` |
| openSUSE | `sudo zypper install nmap` |

## Directamente desde Nmap

```bash
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

`-oX -` hace que Nmap escriba el XML por la salida estándar. Obtienes una línea por puerto. Con `--format jsonl` sale un objeto JSON por decisión; con `--commands`, solo los comandos Nmap.

## Biblioteca NSE incluida

`nse-library/` trae 649 scripts y el `nselib` que necesitan: los 619 scripts oficiales de Nmap 7.992 y aportaciones de la comunidad documentadas. Phronesis usa esta biblioteca por defecto y no busca scripts en ningún otro sitio.

El pool automático incluye scripts oficiales de las categorías `safe`, `default`, `discovery`, `version`, `vuln`, `auth` e `info`, salvo los que además son arriesgados (`intrusive`, `brute`, `dos`, `exploit`, `malware`, `fuzzer`) o `external`. Los scripts oficiales arriesgados requieren `--allow-risky`, los comunitarios `--all-scripts` y los `external` `--allow-external`. Los scripts personales documentados y seguros se incluyen automáticamente en cuanto `--personal-dir` apunta a su carpeta; `--scripts` fuerza cualquier identificador de la lista. Consulta la [biblioteca NSE](https://phronesis.34zy.red/es/guide/bibliotheque-nse/).

## Qué hace

- Lee un XML de Nmap y elige un script por puerto, o `STOP`.
- Acepta el XML por la entrada estándar, así que `nmap ... -oX - objetivo | phronesis` funciona tal cual.
- Puede lanzar él mismo un escaneo `-sV` contra un objetivo autorizado y luego proponer un script.
- Solo ejecuta un script si añades `--run`.
- Lista toda la biblioteca con `phronesis --catalog`.
- Funciona en local, en CPU. El modelo ocupa unos 988 MB en Safetensors o 506 MB en GGUF Q8_0.

## Resultados

171 contextos de laboratorio que el teacher vio durante el entrenamiento (in-sample), con el mismo prompt y la misma configuración en cada fila:

| Método | Acierta la mejor acción | Acierto sin contar STOP | Regret medio | STOP | Salidas no válidas |
|---|---:|---:|---:|---:|---:|
| Siempre STOP | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Regla sencilla | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors, ranking (top 1)** | **87,1 %** | no medido | **0,000081** | 66,7 % | 0 % |
| Phronesis GGUF Q8_0, JSON estricto | 86,6 % | 59,7 % | 0,1096 | 66,7 % | 8,2 % |
| Phronesis GGUF Q8_0, esquema JSON | **94,2 %** | 82,5 % | 0,0000 | 66,7 % | 0 % |
| Oráculo (techo) | 100 % | 100 % | 0 | 66,7 % | 0 % |

El ajuste con esquema JSON es el que hay que usar con el GGUF: elimina las salidas no válidas. En 124 contextos que el modelo no vio nunca en el entrenamiento, el ranking pone el script estrictamente óptimo en primer lugar en el 13,7 % de los casos, y un script útil (recompensa por encima de 0,01 del máximo) en el top 3 en el 76 % de los 80 contextos que lo tienen. `STOP` acierta en 7 de 44 contextos donde no compensa lanzar nada: ese es su punto débil. Esos 124 contextos también sirvieron para elegir esta versión, así que hay que verlos como una comprobación, no como validación. Todo el detalle está en el [benchmark](https://phronesis.34zy.red/es/benchmark/).

## Uso

Analizar un XML que ya tienes:

```bash
phronesis --xml ruta/al/scan.xml --top 8
```

Escanear un objetivo para el que tienes autorización:

```bash
phronesis 10.10.10.5 -p 80,443
```

En Windows, Phronesis usa el Nmap que encuentre en el `PATH` y, si no hay, recurre a WSL. Añade `--run` solo si de verdad quieres ejecutar el script propuesto. La [guía de uso](https://phronesis.34zy.red/es/guide/utilisation/) recoge todas las opciones y formatos de salida.

## Sugerencias ordenadas

`phronesis suggest` ordena varios scripts por puerto y muestra una probabilidad para cada uno, también para tus scripts personales.

```bash
phronesis suggest --xml scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

Estas probabilidades solo valen para estados parecidos al laboratorio de entrenamiento y no están calibradas. Si un puerto tiene más candidatos o un prompt más largo que cualquier caso visto en el entrenamiento, `suggest` te avisa. Las plantillas YAML permiten potenciar, excluir o añadir scripts según el servicio, el producto, el puerto o los hallazgos. Consulta [Sugerencias y plantillas](https://phronesis.34zy.red/es/guide/suggestions/).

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
- GGUF Q8_0, unos 506 MB, para `llama.cpp` con `--jinja`.

Sin gramática, el GGUF a veces escribe una respuesta no válida (8,2 % de los contextos de test). Un `json_schema` que limite `action` a los candidatos y a `STOP` deja las salidas no válidas en el 0 % y lleva el acuerdo al 94,2 % en el test. Úsalo.

## MCP y skill de Claude

Usa Phronesis desde Claude para ordenar scripts NSE de un XML de Nmap sin ejecutar un escaneo. La configuración del conector y del skill está en la [guía MCP](https://phronesis.34zy.red/es/mcp/).

## Documentación

- [Inicio](https://phronesis.34zy.red/es/)
- [Instalación](https://phronesis.34zy.red/es/installation/)
- [Primeros pasos](https://phronesis.34zy.red/es/quickstart/)
- [El modelo](https://phronesis.34zy.red/es/modele/)
- [Benchmark](https://phronesis.34zy.red/es/benchmark/)
- [Biblioteca NSE](https://phronesis.34zy.red/es/guide/bibliotheque-nse/)
- [Sugerencias y plantillas](https://phronesis.34zy.red/es/guide/suggestions/)
- [Uso](https://phronesis.34zy.red/es/guide/utilisation/)
- [Cómo funciona](https://phronesis.34zy.red/es/guide/architecture/)
- [Seguridad](https://phronesis.34zy.red/es/guide/securite/)
- [Despliegue](https://phronesis.34zy.red/es/guide/deploiement/)
- [Licencia y enlaces](https://phronesis.34zy.red/es/guide/references/)

## Limitaciones

- Una sugerencia no significa que el objetivo o el alcance estén autorizados.
- El benchmark sale de un laboratorio controlado, no de auditorías reales.
- `STOP` es débil en entornos nuevos: acierta en 7 de 44 contextos frescos que no necesitan ningún script.
- `--run` ejecuta de verdad los scripts propuestos. Revisa antes el comando, el script y el objetivo.
- Un script NSE personal es código ejecutable que aportas tú.

## Licencia

El proyecto y el modelo se publican bajo licencia Apache 2.0. Consulta `LICENSE`.
