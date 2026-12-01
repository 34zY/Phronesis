# Benchmark

## Qué se comparó

Cinco filas de comparación, sobre los mismos 171 contextos. Las dos primeras no usan el modelo; las demás usan el mismo prompt y la misma configuración:

- **STOP siempre**: nunca lanza ningún script.
- **Regla simple**: prioridad fija entre los candidatos, `STOP` si ninguno encaja.
- **Phronesis Safetensors**: el modelo que usa `nmap_select.py` y la ruta `suggest`.
- **Phronesis GGUF Q8_0**: el formato portable para llama.cpp, con JSON estricto o con `json_schema`.
- **Oráculo**: la mejor acción observada en cada contexto. Es un techo teórico, no un método ejecutable.

El conjunto tiene 171 contextos de laboratorio, repartidos en 57 familias con 3 estados por familia. En 114 contextos, la mejor decisión es `STOP`. En 57, una acción aporta algún beneficio. La decodificación es voraz, con 32 tokens y una semilla fija.

El **regret** es la diferencia entre la recompensa de la mejor acción y la de la elegida. Cuanto menor, mejor. La columna **Acuerdo sin STOP** solo cuenta los 57 contextos en los que una acción es útil. Una **salida no válida** es una respuesta que no es un identificador proporcionado ni `STOP`.

## Resultados

Versión actual, in-sample (estos contextos se usaron en el entrenamiento):

| Método | Acuerdo con la acción óptima | Acuerdo sin STOP | Regret medio | STOP | Salidas no válidas |
|---|---:|---:|---:|---:|---:|
| STOP siempre | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Regla simple | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors, ranking (top 1)** | **87,1 %** | no medido | **0,000081** | 66,7 % | 0 % |
| Phronesis Safetensors, generación libre | 94,3 % de las respuestas válidas | no medido | no medido | no medido | 8,2 % |
| Phronesis GGUF Q8_0, JSON estricto | 86,6 % | 59,7 % | 0,1096 | 66,7 % | 8,2 % |
| Phronesis GGUF Q8_0, esquema JSON | **94,2 %** | 82,5 % | 0,0000 | 66,7 % | 0 % |
| Oráculo (techo, no ejecutable) | 100 % | 100 % | 0 | 66,7 % | 0 % |

Latencia en CPU (16 hilos, 64 GB de RAM), versión actual: mediana de 2,5 s para el Safetensors (153 contextos de test), mediana de 1,7 s y p95 de 1,9 s para el GGUF (171 contextos). La versión anterior dio medianas de 7,4 s para el Safetensors y 1,8 s para el GGUF, en una CPU de 16 hilos y 64 GB de RAM. En GPU (RTX 4070 Ti SUPER), la mediana de puntuación por contexto es de 0,56 s en el test.

## Lectura

Con `json_schema`, el GGUF elige la acción óptima en el 94,2 % de los contextos y no produce ninguna salida no válida. Sin esquema, el 8,2 % de sus respuestas no sirven, por los bloques Markdown o por un identificador inventado. La ruta `suggest` y la generación libre dan la misma decisión en cada respuesta válida del test.

STOP siempre alcanza un 66,7 % de acuerdo solo porque 114 de los 171 contextos tienen `STOP` como respuesta correcta. No encuentra ninguna de las 57 acciones útiles. La regla simple nunca se detiene y rara vez acierta la acción, pero su regret sigue siendo mejor que el de STOP siempre.

La tasa de `STOP` del 66,7 % refleja la composición del conjunto. No significa que un tercio de los escaneos pueda evitarse en la práctica.

## Límites

- **Esto no es una prueba de generalización.** Los 171 contextos se usaron en el entrenamiento. El benchmark mide situaciones ya vistas.
- El laboratorio está controlado: servicios y versiones conocidos, sin auditorías con clientes.
- Una sola ejecución, una semilla y decodificación voraz.
- La latencia depende de la máquina y de su carga.
- Los dos formatos comparten los mismos pesos, pero la cuantización Q8_0 cambia las decisiones mientras no se imponga una gramática.
- El benchmark mide el modelo sobre listas de candidatos fijas. La biblioteca incluida puede proponer otros candidatos en uso real.

## Comprobación rápida

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

Este comando comprueba que el modelo carga y elige un script del XML de demostración, sin tráfico de red. No reproduce la tabla.

!!! note "Datos de reproducción"
    Los contextos de entrenamiento y de evaluación no se publican en el repositorio. Los comandos de medición de esta página documentan el protocolo. Los resultados brutos están en `reports/`.

## Sugerencias ordenadas

La ruta `phronesis suggest` puntúa cada candidato de la lista con el mismo modelo y después normaliza las puntuaciones.

Mediciones con temperatura 1,0 (el valor incluido). El split de test sale del corpus de destilación: estas cifras son **in-sample**.

| Split | Contextos | Top-1 | MRR | NDCG@5 | NLL | Brier | ECE | STOP | Regret | Mediana (GPU) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 171 | 87,13 % (82,5 a 91,2) | 0,921 | 0,9997 | 0,286 | 0,150 | 0,063 | 66,7 % | 0,000081 | 0,56 s |

En el test, la coincidencia top-1 entre el ranking por secuencia y la generación es del 100 % en las respuestas válidas: el ranking reproduce la decisión del modo de una sola acción. El NDCG se mantiene cerca de 1 porque las recompensas de los candidatos están muy juntas; la señal útil está en el top-1, el MRR y el regret.

## Fuera del entrenamiento

Los 171 contextos de test están en el corpus de destilación. Para medir otra cosa, se tomaron 124 contextos de `rlvr-53`, `rlvr-real` y `rlvr-synth`, ausentes de las filas de destilación. La prueba de no solapamiento es exacta: cero entradas idénticas con las filas destiladas. Diecinueve contextos siguen cerca después de enmascarar host, puerto y servicio.

Estos 124 contextos sirvieron para diagnosticar la versión anterior y luego para elegir la actual. Ya no son un conjunto de validación limpio: tómalos como una comprobación.

| Conjunto | Contextos | Top-1 | MRR | NDCG@5 | NLL | ECE | STOP | Regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test, in-sample | 171 | 87,13 % | 0,921 | 0,9997 | 0,286 | 0,063 | 66,7 % | 0,000081 |
| nuevo, comprobación | 124 | **13,7 %** | 0,368 | 0,596 | 2,625 | 0,216 | 9,7 % | 0,127 |

De estos 124 contextos, 80 tienen al menos un script útil (recompensa por encima de 0,01 del máximo) y 44 no tienen ninguno. Medido sobre los 124, tomando el script útil mejor clasificado:

| Métrica | Valor |
|---|---:|
| Script útil en el top 1 | 65,0 % |
| Script útil en el top 3 | 76,3 % |
| Script útil en el top 5 | 92,5 % |
| `STOP` elegido donde no hay nada útil | 7 de 44 |
| `STOP` elegido donde hay un script útil | 2 de 80 |

El top-1 estricto es bajo porque el script exacto óptimo es solo una elección entre varias razonables en estos estados. El ranking aguanta mejor que el top-1 estricto. La decisión de parar es el punto débil: el modelo propone scripts donde una persona se detendría.

El `nseft/calibration.json` incluido sigue en `calibration_scope: none`, temperatura 1.0, `calibrated: false`. En el conjunto de comprobación, la temperatura que minimiza la NLL es 3,0; reduce el ECE de 0,216 a 0,043 sin cambiar el top-1. No se incluye, porque estos contextos ya sirvieron para elegir el modelo.

En la práctica, las probabilidades mostradas solo tienen sentido en estados cercanos al laboratorio del corpus de entrenamiento. En un objetivo o un entorno desconocido, la recomendación no es fiable.

!!! warning "Protección"
    `phronesis suggest` marca cada puerto cuyo estado sale del rango del corpus de entrenamiento, es decir, más de 14 candidatos o más de 1.572 tokens de prompt. La salida JSONL lleva entonces `"in_training_range": false` y un aviso resume cuántos puertos afecta.

```powershell
python scripts\benchmark_suggestions.py --split-dir data\rlvr-full\prepared --split test --generation
python scripts\benchmark_phronesis.py --split test --model-dir ship\hf --gguf ship\hf\phronesis-q8_0.gguf --json-schema

python scripts\benchmark_suggestions.py --contexts data\fresh-contexts.jsonl --generation --tag fresh
```

!!! warning "La calibración escribe `nseft/calibration.json` por defecto"
    `calibrate_probabilities.py` sustituye el fichero incluido si no se indica `--output`. El fichero incluido dice `calibration_scope: none` y temperatura 1.0. Un ajuste in-sample cambia las probabilidades mostradas: mantén `--output` apuntando a un fichero aparte hasta validar el conjunto nuevo.

`benchmark_suggestions.py` escribe `reports/<tag>-<split>.json`, `.md`, `.csv` y las puntuaciones por contexto. `benchmark_phronesis.py` mide el GGUF a través de `llama-server`, con o sin `--json-schema`. `calibrate_probabilities.py` ajusta la temperatura sobre validación y escribe `nseft/calibration.json` si se le pide.
