# Despliegue

## Matriz de uso

| Escenario | Sistema y software | Hardware |
|---|---|---|
| Analizar un XML con Phronesis | Windows, Linux o macOS x64; Python 3.10 como mínimo (probado con 3.11); PyTorch; dependencias de `requirements.txt`; pesos del modelo | CPU suficiente, GPU opcional |
| Escaneo activo en Linux | Todo lo anterior y Nmap nativo | Red hacia el objetivo autorizado |
| Escaneo activo en Windows | Nmap nativo en el PATH, o WSL con Nmap en la distribución | Red desde el host o desde WSL |
| Servir el GGUF | llama.cpp con `--jinja` | CPU o GPU según el build de llama.cpp |

## Modelo y espacio en disco

- Safetensors: unos 988 MB, lo usa el wrapper.
- GGUF Q8_0: unos 506 MB, para llama.cpp.
- Biblioteca NSE: unos 25 MB, en `nse-library/`.
- Reserva espacio para el modelo, el catálogo NSE y los resultados de los escaneos.

No hace falta GPU para analizar un XML. El benchmark en CPU de la versión anterior da una mediana de 7,4 s por decisión con el Safetensors; la versión actual aún no se ha medido en CPU. La memoria disponible tiene que cubrir el modelo y el contexto que le envías.

## Instalación

Instala PyTorch por separado y después las dependencias del proyecto:

```powershell
python -m pip install torch
python -m pip install -r requirements.txt
python -m pip install -e .
```

El modelo viene en `ship/hf/`, con `model/` como alternativa. Para otra ubicación, usa `--model-dir`. La biblioteca NSE viene en `nse-library/`; para otra raíz de biblioteca, usa la opción `--datadir` de Phronesis.

## Biblioteca y NMAPDIR

El wrapper pasa `NMAPDIR=nse-library/` al Nmap que ejecuta el script. Así Nmap encuentra los scripts y el `nselib` incluidos sin perder sus archivos de datos instalados. No uses en su lugar la opción `--datadir` de Nmap: también sustituiría los archivos de datos de Nmap, no solo los scripts.

En Windows, Phronesis usa el Nmap del PATH; si pasa por WSL, la ruta se convierte en `/mnt/...`.

## Uso sin conexión

Una vez que el modelo está en su sitio, analizar un XML no necesita acceso a la red. No lanza Nmap ni envía nada a un servicio remoto.

```powershell
phronesis --xml scan.xml --top 8
```

## Windows y WSL

En Windows, el wrapper usa el Nmap del PATH y solo recurre a WSL como alternativa. En ese caso, instala Nmap en la distribución WSL que uses y comprueba que las rutas se puedan convertir: el wrapper convierte las rutas del modelo y de los scripts a `/mnt/...`.

## Comprobación

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

o, sin instalar el comando:

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

Este comando carga el modelo, muestra una propuesta y no ejecuta ningún script.
