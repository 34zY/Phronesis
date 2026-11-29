# Sugerencias, probabilidades y plantillas

`phronesis suggest` clasifica varios scripts por puerto en lugar de elegir uno solo. Cada candidato recibe una puntuación de secuencia y una probabilidad condicionada a la lista recibida.

## Uso

```powershell
phronesis suggest --xml examples\demo-scan.xml --all-scripts --top-k 5
phronesis suggest --xml scan.xml --templates templates --format jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 8
```

Opciones principales:

- `--max-candidates N`: número de scripts puntuados por puerto, 24 por defecto.
- `--all-candidates`: puntúa todo el pool filtrado en lugar de limitarlo.
- `--top-k N`: número de sugerencias mostradas.
- `--min-prob P`: oculta las sugerencias por debajo de este umbral.
- `--stop-threshold P`: decide STOP si su probabilidad supera este umbral.
- `--all-scripts`: añade los scripts seguros de la comunidad al pool.
- `--allow-risky`: permite los scripts oficiales intrusive, brute, dos, exploit, malware y fuzzer.
- `--allow-external`: permite los scripts que contactan con un servicio de terceros.
- `--templates DOSSIER`: carga plantillas YAML.
- `--profile FICHIER`: carga un perfil de valores por defecto.
- `--explain`: añade los motivos que vienen de las plantillas. Sin plantillas, no se añade nada.

## Probabilidades, con honestidad

El modelo se destiló sobre `rlvr-full2`, que contiene los splits de validación y de test del benchmark. Por tanto, las probabilidades que se muestran en esos contextos son **in-sample** y están condicionadas a la lista de candidatos. El archivo incluido lleva `calibration_scope: none`; un alcance `in_sample` solo aparece tras un ajuste, y `fresh_contexts` exige el conjunto nuevo. No las leas como una frecuencia de descubrimiento validada.

La temperatura de la softmax se ajusta con `scripts/calibrate_probabilities.py`, minimizando la NLL. El ajuste no convierte la puntuación en una probabilidad validada, y para escribir `calibrated: true` sigue haciendo falta un conjunto nuevo etiquetado y con prueba de que no está en `data/distill.jsonl`.

El archivo `nseft/calibration.json` documenta la temperatura elegida, el alcance y los límites. La versión incluida no se ha ajustado: `temperature` vale 1,0, `calibration_scope` vale `none` y `calibrated` vale `false`. El mejor NLL del split de validación está en torno a 3,0, pero no se publica ningún ajuste mientras no se mida el conjunto nuevo.

Los scripts personales se puntúan en zero-shot. Su puntuación refleja lo plausibles que son el identificador y la descripción, no una probabilidad validada.

## Plantillas

Una plantilla (template) es un archivo YAML o JSON, sin código. Compara el estado de Nmap y ajusta los candidatos:

```yaml
schema: 1
id: http-any-port
when:
  service: [http, https, domain]
  product: ["*nginx*", "*apache*", "*httpd*"]
apply:
  scripts: ["http-*", "ssl-*"]
  add: ["http-title"]
  exclude: ["http-brute", "*-dos"]
  logit_boost: 0.7
  stop: false
```

- `when`: condiciones AND; las listas son OR; los globs no distinguen mayúsculas y minúsculas.
- `scripts`: scripts que ya son candidatos y se quieren potenciar.
- `add`: añade un script del catálogo, solo si los filtros de seguridad lo permiten.
- `exclude`: quita candidatos; tiene prioridad sobre los boosts.
- `logit_boost`: ajuste aditivo en el espacio logit.
- `stop`: fuerza STOP para los puertos que coinciden.

Ejemplos incluidos: `templates/http-any-port.yaml`, `templates/wordpress.yaml`.

## Perfiles

Un perfil YAML o JSON fija los valores por defecto de una sesión, sin código:

```powershell
phronesis suggest --xml scan.xml --profile templates/example-profile.yaml
```

Puede ajustar las plantillas, el pool, `top_k`, `max_candidates`, `min_prob`, `stop_threshold`, el formato, las rutas y el device. Las opciones que pases explícitamente en la línea de comandos tienen prioridad. Las rutas relativas parten de la carpeta del perfil. Se rechaza un perfil de más de 64 KiB o con una clave desconocida.

## Scripts personales

```powershell
phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts
```

Un script personal se incluye automáticamente si está documentado, clasificado como seguro y colocado en una carpeta dedicada. Los scripts sin descripción o sin categorías siguen siendo explícitos. Si un identificador coincide con uno oficial, gana el oficial por defecto; `--personal-overrides` invierte la prioridad.

## Actualización de la base

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online
phronesis update-db --rollback
```

`update-db` construye una biblioteca de staging, verifica los hashes y el catálogo, guarda una copia de la biblioteca anterior y después la sustituye. No toca ni el modelo, ni las plantillas, ni los scripts personales. No se ejecuta ningún script durante la actualización. El registro fija el SHA-256 de los archivos comprimidos y solo accede a la red con `--online`. Las fuentes sin licencia se incluyen con un aviso; `--strict-license` las bloquea. Consulta [Biblioteca NSE](bibliotheque-nse.md).

## Límites

- Una probabilidad depende de la lista recibida; añadir un candidato cambia los valores.
- La puntuación es una suma de log-probabilidades, sin normalizar por longitud: un identificador largo puede salir ligeramente penalizado.
- En CPU, el modelo funciona en float32. Puntuar cuesta una mediana de 0,37 s por puerto en el split de test, con 3 a 5 candidatos, prompt incluido (versión anterior, misma arquitectura). El coste crece con el número de candidatos y la longitud del prompt.
- Un puerto con más de 14 candidatos o más de 1.572 tokens de prompt se sale del rango de entrenamiento. `suggest` lo señala con un aviso y con `"in_training_range": false` en JSONL. Fuera del entrenamiento, el top-1 estricto en el conjunto de comprobación es del 13,7 %.
- Las plantillas no pueden saltarse los filtros de seguridad.
- `update-db` verifica la integridad por hash y commit, no la autenticidad de una fuente comprometida.
