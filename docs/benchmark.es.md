# Benchmark

## Qué se ha comparado

Cinco filas de comparación, sobre los mismos 171 contextos. Las dos primeras no pasan por el modelo; las dos siguientes usan el mismo prompt y los mismos parámetros:

- **STOP siempre**: nunca lanza un script.
- **Regla simple**: prioridad fija entre los candidatos, `STOP` si ninguno encaja.
- **Phronesis Safetensors**: el modelo que usa `nmap_select.py`.
- **Phronesis GGUF Q8_0**: el formato portable para llama.cpp.
- **Oráculo**: la mejor acción observada en cada contexto. Es un techo teórico, no un método ejecutable.

El conjunto tiene 171 contextos de laboratorio, repartidos en 57 familias con 3 estados por familia. En 114 contextos, la mejor decisión es `STOP`. En 57, una acción aporta una ganancia. La decodificación es greedy, con 32 tokens y una semilla fija.

El **regret** es la diferencia entre la recompensa de la mejor acción y la de la acción elegida. Cuanto más bajo, mejor. La columna **Acuerdo sin STOP** solo cuenta los 57 contextos en los que una acción es útil. Una **salida no válida** es una respuesta que no es ni un identificador recibido ni `STOP`.

## Resultados

| Método | Acuerdo con la acción óptima | Acuerdo sin STOP | Regret medio | STOP | Salidas no válidas |
|---|---:|---:|---:|---:|---:|
| STOP siempre | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Regla simple | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors** | **87,1 %** | **61,4 %** | **0,000056** | **66,7 %** | **0 %** |
| Phronesis GGUF Q8_0 | 25,7 % | 59,6 % | 0,0325 | 10,5 % | 1,2 % |
| Phronesis GGUF Q8_0, esquema JSON | 24,6 % | 59,6 % | 0,0209 | 9,4 % | 0 % |
| Oráculo (techo, no ejecutable) | 100 % | 100 % | 0 | 66,7 % | 0 % |

La latencia se mide por decisión, sin calentamiento, en una CPU de 16 hilos con 64 GB de RAM. El Safetensors tarda una mediana de 7,4 s con un p95 de 8,5 s. El GGUF, una mediana de 1,8 s con un p95 de 2,3 s.

## Cómo leerlo

El modelo Safetensors se detiene en los 114 contextos en los que `STOP` es óptimo y nunca se detiene en los 57 contextos accionables. En esos 57, elige la acción exactamente óptima 35 veces. El resto de sus elecciones quedan cerca del óptimo, de ahí un regret medio de 0,000056.

STOP siempre alcanza un 66,7 % de acuerdo solo porque 114 de los 171 contextos tienen `STOP` como respuesta correcta. No encuentra ninguna de las 57 acciones útiles. La regla simple nunca se detiene y rara vez acierta con la acción, pero su regret sigue siendo mejor que el de STOP siempre.

El GGUF Q8_0 no equivale al Safetensors en sus decisiones. Su fila de la tabla usa un parser tolerante, que quita las fences de Markdown. Con JSON estricto, el 54,4 % de sus salidas no se pueden parsear. Incluso con el parser tolerante, rara vez se detiene y su regret se queda en 0,0325.

La tasa de `STOP` del 66,7 % refleja cómo está compuesto el conjunto. No significa que en la práctica se pueda evitar un tercio de los escaneos.

## Límites

- **No es una prueba de generalización.** Los 171 contextos se usaron para entrenar el modelo. El benchmark mide situaciones ya vistas.
- El laboratorio es controlado: servicios y versiones conocidos, sin encargos de clientes.
- Una sola ejecución, con una sola semilla y decodificación greedy.
- Las latencias dependen de la máquina y de su carga.
- Los dos formatos comparten los mismos pesos, pero la cuantización Q8_0 cambia las decisiones.
- El benchmark mide el modelo sobre conjuntos de candidatos fijos. En un uso real, la biblioteca incluida puede proponer otros candidatos.

## Comprobación rápida

```powershell
python nmap_select.py --xml examples/quickstart-scan.xml --top 8
```

Este comando comprueba que el modelo se carga y elige un script sobre el XML de demostración, sin tráfico de red. No reproduce la tabla.

!!! note "Datos para reproducir"
    Los contextos de entrenamiento y de evaluación no están publicados en el repositorio. Los comandos de medición de esta página documentan el protocolo. Los resultados brutos están en `reports/`.

## Sugerencias clasificadas

El modo `phronesis suggest` puntúa cada candidato de la lista con el mismo modelo y después normaliza las puntuaciones. Los comandos que lo miden sin conexión, sin tráfico de red, están más abajo, en la sección «Fuera del entrenamiento».

Mediciones obtenidas con temperatura 1,0 (el valor incluido). Los dos splits vienen del corpus de destilación: estas cifras son **in-sample**.

| Split | Contextos | Top-1 | MRR | NDCG@5 | NLL | Brier | ECE | STOP | Regret | Mediana |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test | 171 | 87,13 % (82,5 a 91,2) | 0,936 | 0,9999 | 0,587 | 0,233 | 0,120 | 66,7 % | 0,000056 | 12,7 s |
| validation | 147 | 86,39 % (81,6 a 91,2) | 0,932 | 0,9999 | 0,565 | 0,237 | 0,123 | 66,7 % | 0,000039 | 16,1 s |

Estas medianas son del cálculo en bfloat16. En CPU, el modelo ahora funciona en float32. En los 171 contextos de test, el top-1, el MRR, el STOP y el regret no cambian, el NLL pasa de 0,587 a 0,589 y la mediana baja a 0,37 s por contexto (`reports/suggestions-test-fp32-test.json`).

En el test, el acuerdo top-1 entre la clasificación por secuencia y la generación es del 100 % en 171 contextos, sin salidas no válidas: la clasificación reproduce exactamente la decisión del modo de una acción. El NDCG se queda cerca de 1 porque las recompensas de los candidatos están muy juntas; la diferencia útil se ve en el top-1, el MRR y el regret. El mejor NLL se da con una temperatura de 3,0, mientras que el valor incluido es 1,0: eso lo tiene que decidir la calibración, no esta tabla.

## Fuera del entrenamiento

Los 171 contextos del benchmark están en el corpus de destilación. Para medir otra cosa, se tomaron 124 contextos de `rlvr-53`, `rlvr-real` y `rlvr-synth`, que no aparecen en `data/distill.jsonl`. La prueba de no solapamiento es exacta: cero identidades en común con las filas destiladas. Diecinueve contextos siguen siendo parecidos tras enmascarar el host, el puerto y el servicio.

| Conjunto | Contextos | Top-1 | MRR | NDCG@5 | NLL | ECE | STOP | Regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| test, in-sample | 171 | 87,13 % | 0,936 | 0,9999 | 0,587 | 0,120 | 66,7 % | 0,000056 |
| nuevo, fuera del entrenamiento | 124 | **0,81 %** | 0,135 | 0,153 | 6,522 | 0,657 | 0 % | 0,227 |

El modelo no generaliza a estos contextos. Nunca responde `STOP`, aunque 44 de los 124 contextos tienen `STOP` como acción óptima. Los estados nuevos también son más grandes: 14 candidatos y unos 1220 tokens de prompt, frente a 3 a 5 candidatos y 340 a 590 tokens en el corpus de entrenamiento.

Dos comprobaciones descartan un error de medición. La clasificación no depende del número de candidatos: limitando cada fila a 3 candidatos, el top-1 en el conjunto nuevo se queda en el 6,0 %. Y un ajuste de temperatura sobre este conjunto nuevo, con 86 contextos de ajuste y 38 de validación, da una temperatura de 10,0, el límite superior de la rejilla, con un top-1 del 2,6 % en validación. Así que, en estos estados, el modelo se equivoca y además está demasiado seguro.

El archivo incluido `nseft/calibration.json` se deja sin cambios a propósito: `calibration_scope: none`, temperatura 1,0, `calibrated: false`. El informe completo está en `reports/calibration-fresh.json`.

En la práctica: las probabilidades mostradas solo tienen sentido en estados parecidos al laboratorio del corpus de entrenamiento. Con un objetivo o un entorno desconocido, la recomendación no es fiable.

!!! warning "Salvaguarda"
    `phronesis suggest` señala cada puerto cuyo estado se sale del rango del corpus de entrenamiento, es decir, más de 5 candidatos o más de 677 tokens de prompt. En ese caso, la salida JSONL lleva `"in_training_range": false` y un aviso resume cuántos puertos están afectados.

```powershell
python scripts\benchmark_suggestions.py --split test --generation
python scripts\measure_agreement.py

python scripts\build_fresh_contexts.py
python scripts\benchmark_suggestions.py --contexts data\fresh-contexts.jsonl --tag fresh
python scripts\calibrate_probabilities.py --rows reports\fresh-test.rows.jsonl --fresh --allow-calibrated --output reports\calibration-fresh.json
```

!!! warning "La calibración escribe `nseft/calibration.json` por defecto"
    `calibrate_probabilities.py` sustituye el archivo incluido si no indicas `--output`. El archivo incluido indica `calibration_scope: none` y una temperatura de 1,0. Un ajuste in-sample cambia las probabilidades mostradas: mantén `--output` apuntando a un archivo aparte mientras el conjunto nuevo no esté validado.

El conjunto nuevo contiene 124 contextos, 118 entradas únicas. Diecinueve son `near`: su estado se vuelve idéntico a un estado destilado tras enmascarar el host, el puerto y el servicio. La opción `--exclude-near` de `calibrate_probabilities.py` los quita para un ajuste más estricto.

`benchmark_suggestions.py` escribe `reports/suggestions-<split>.json`, `.md`, `.csv` y las puntuaciones por contexto. `measure_agreement.py` compara el top-1 de la secuencia con el top-1 de la generación sobre los mismos prompts. `calibrate_probabilities.py` ajusta la temperatura sobre la validación y escribe `nseft/calibration.json`.

Las mediciones sobre los splits de `data/rlvr-full/prepared` siguen siendo **in-sample**: `rlvr-full2`, que se usó para la destilación, contiene esos mismos contextos. Los contextos `rlvr-53`, `rlvr-real` y `rlvr-synth` no aparecen en `data/distill.jsonl` y sirven de conjunto nuevo. `calibrated: true` exige una validación aparte sobre este conjunto nuevo, no un ajuste sobre las mismas filas.
