# Instalación

Phronesis funciona en local, en CPU. No envía tráfico de red por sí mismo y puede analizar un XML de Nmap que ya hayas recogido.

## Requisitos

| Uso | Qué necesitas |
|---|---|
| Analizar un XML existente | Python 3.10 como mínimo (probado con 3.11), PyTorch, las dependencias del proyecto, los pesos del modelo |
| Lanzar un escaneo en directo | Todo lo anterior, Nmap instalado, autorización explícita para el objetivo |
| Escaneo en directo en Windows | Nmap nativo en el PATH, o WSL con Nmap en la distribución que uses |

El modelo Safetensors ocupa unos 988 MB y el GGUF Q8_0 unos 506 MB. No hace falta GPU para analizar un XML. La RAM tiene que cubrir el modelo y el contexto que le envías.

## Configuración mínima

| Recurso | Mínimo | Recomendado |
|---|---|---|
| Sistema | Windows 10, Linux o macOS de 64 bits | |
| Python | 3.10 | 3.11 |
| Procesador | x86-64 o ARM64 compatible con PyTorch, 4 núcleos | 8 núcleos o más |
| RAM, Safetensors (`phronesis`, `suggest`) | 6 GB | 8 GB |
| RAM, GGUF con `llama.cpp` | 2 GB | 4 GB |
| Disco | 3 GB: pesos Safetensors, PyTorch para CPU, dependencias y biblioteca NSE | 4 GB con el GGUF |
| GPU | ninguna | opcional, CUDA |
| Nmap | solo para escanear en directo | |

Estas cifras salen de una medición real. En CPU, Phronesis carga los pesos en float32: el proceso ocupa 2,6 GB de RAM tras la carga, con un pico de 3,6 GB al puntuar un puerto con 14 candidatos. El servidor `llama.cpp` del GGUF llega como máximo a 650 MB. La máquina de prueba es un Intel Core de 8 núcleos y 16 hilos, con Windows 11, Python 3.11 y PyTorch 2.6. La puntuación tarda una mediana de 1,7 a 2,6 s por puerto con 3 a 5 candidatos, y unos 6,8 s con 14 candidatos. Un procesador más lento alarga estos tiempos sin cambiar los resultados.

!!! note "PyTorch se instala aparte"
    `requirements.txt` no fija PyTorch, para no romper una instalación CUDA que ya tengas. Instala la versión adecuada para tu máquina desde el [selector oficial de PyTorch](https://pytorch.org/get-started/locally/) y después el resto.

!!! tip "PyTorch sin GPU"
    En Linux, `pip install torch` descarga por defecto una versión CUDA muy pesada. Para usar solo CPU: `pip install torch --index-url https://download.pytorch.org/whl/cpu`. En Windows, la wheel por defecto ya sirve para CPU.

## Obtener el código

```bash
git clone https://github.com/34zY/Phronesis.git
cd Phronesis
```

Los pesos no están en el repositorio Git. Descárgalos de Hugging Face en `ship/hf`, que es donde Phronesis los busca por defecto:

```bash
python -m pip install huggingface_hub
hf download 34zY/Phronesis --local-dir ship/hf
```

## Instalar el paquete

=== "Windows"

    ```powershell
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

=== "Linux y macOS"

    ```bash
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install --upgrade pip
    python -m pip install torch
    python -m pip install -r requirements.txt
    python -m pip install -e .
    ```

La instalación crea el comando `phronesis`. También puedes lanzar el script directamente con `python nmap_select.py`.

## Dónde están los archivos

| Elemento | Ubicación |
|---|---|
| Pesos Safetensors, tokenizer y plantilla de chat | `ship/hf/` |
| Pesos alternativos | `model/`, se usa si falta `ship/hf/` |
| Biblioteca NSE incluida | `nse-library/` |
| Ejemplo de escaneo sin conexión | `examples/quickstart-scan.xml` |

!!! tip "Modelo en otra ubicación del disco"
    `--model-dir chemin/vers/le/dossier` apunta a cualquier carpeta que contenga `model.safetensors`, `tokenizer.json` y `chat_template.jinja`. La ficha [:simple-huggingface: 34zY/Phronesis](https://huggingface.co/34zY/Phronesis) todavía es privada: pide acceso desde el [:fontawesome-brands-github: repositorio de Phronesis en GitHub](https://github.com/34zY/Phronesis).

## Comprobar la instalación

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

El modelo se carga, elige un script o `STOP` y muestra el comando de Nmap correspondiente sin ejecutarlo. Este comando no envía tráfico. Tras la carga del modelo, la puntuación en CPU tarda una mediana de 1,7 a 2,6 s por puerto con 3 a 5 candidatos, y unos 6,8 s con 14 candidatos.

Para comprobar la biblioteca NSE y su estado:

```powershell
phronesis --catalog
phronesis update-db --check
```

`--catalog` lista los scripts disponibles. `update-db --check` verifica la integridad de la biblioteca local (hashes y manifest) sin leer el registro y sin modificar nada.

## Problemas habituales

| Síntoma | Causa probable | Solución |
|---|---|---|
| `modèle Phronesis introuvable` | Carpeta `ship/hf/` ausente o incompleta | Pasa `--model-dir` con una carpeta que contenga los pesos |
| `phronesis` no se reconoce tras la instalación | Entorno virtual no activado | Vuelve a activar `.venv` o lanza `python nmap_select.py` |
| Nmap no se encuentra en Windows | Nmap no está ni en el PATH ni en WSL | Instala Nmap, o pasa el XML que ya tienes |
| Análisis muy lento | Ejecución en CPU, varios puertos | Reduce `--top`, o usa una GPU con `--device cuda` |
| Error CUDA al cargar | PyTorch instalado sin CUDA | Reinstala PyTorch con la versión CUDA adecuada |

## Siguientes pasos

- [Primeros pasos](quickstart.md) para obtener una primera decisión.
- [Uso](guide/utilisation.md) para las opciones y los formatos de salida.
- [Biblioteca NSE](guide/bibliotheque-nse.md) para añadir scripts y actualizar la base.

El código y el seguimiento de incidencias están en el [:fontawesome-brands-github: repositorio de Phronesis en GitHub](https://github.com/34zY/Phronesis). La ficha del modelo está en [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis).
