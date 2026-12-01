<div class="ph-banner" markdown="1">

![Phronesis, selector de scripts NSE para Nmap](assets/phronesis-banner.webp)


<img src="assets/explainer-en.svg" alt="Animated walkthrough: a scan state goes in, Phronesis ranks the NSE scripts for each port" width="760">
</div>

<div class="ph-hero" markdown="1">

# Phronesis

**El selector de scripts NSE de Nmap que tiene en cuenta lo que el escaneo ya sabe.**

Phronesis recibe el estado de un escaneo (puertos abiertos, servicios identificados y resultados ya recogidos) y una lista de scripts candidatos. Devuelve un único identificador de script, o `STOP` si ninguno compensa su coste. El wrapper muestra el comando de Nmap correspondiente sin ejecutarlo.

[:fontawesome-brands-github: Repositorio de Phronesis en GitHub](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: Ficha del modelo](https://huggingface.co/34zY/Phronesis){ .md-button .md-button--primary }

</div>

![Licencia Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-E8C46A)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-00E08A)
![Decisión sin conexión](https://img.shields.io/badge/d%C3%A9cision-hors%20ligne-8E1C5B)
![Plataformas](https://img.shields.io/badge/CPU-Windows%20%7C%20Linux%20%7C%20macOS-4A0E5C)

<span class="ph-badge ph-badge--warn">Resultados in-sample</span>

![Phronesis clasificando hasta 4 scripts NSE por puerto, con probabilidades y STOP](assets/phronesis-suggest.gif)

## Arranca con un solo comando

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Este comando analiza un XML de demostración sin enviar tráfico de red. Muestra el script elegido y el comando de Nmap correspondiente, sin ejecutarlo. Si todavía no lo has instalado, empieza por la [instalación](installation.md) y sigue con los [primeros pasos](quickstart.md).

## Qué hace el proyecto

- Analiza un XML de Nmap existente y elige un script por puerto, o `STOP`.
- Lee el XML desde la entrada estándar, así que `nmap ... -oX - cible | phronesis` funciona.
- Puede lanzar un reconocimiento `-sV` sobre un objetivo autorizado antes de proponer un script.
- Solo ejecuta un script si añades `--run` de forma explícita.
- Incluye una biblioteca NSE lista para usar, con un pool automático limitado a scripts oficiales no peligrosos.
- Funciona en local, en CPU, sin llamadas de red para tomar la decisión.

## Resultados medidos

Sobre 171 contextos de laboratorio. Los dos métodos basados en el modelo usan el mismo prompt y los mismos parámetros; las demás filas sirven de referencia:

| Método | Acuerdo con la acción óptima | Acuerdo sin STOP | Regret medio | STOP | Salidas no válidas |
|---|---:|---:|---:|---:|---:|
| STOP siempre | 66,7 % | 0,0 % | 0,1141 | 100 % | 0 % |
| Regla simple | 0,6 % | 1,8 % | 0,0458 | 0 % | 0 % |
| **Phronesis Safetensors, ranking (top 1)** | **87,1 %** | no medido | **0,000081** | **66,7 %** | **0 %** |
| Phronesis GGUF Q8_0, JSON estricto | 86,6 % | 59,7 % | 0,1096 | 66,7 % | 8,2 % |
| Phronesis GGUF Q8_0, esquema JSON | **94,2 %** | 82,5 % | 0,0000 | 66,7 % | 0 % |
| Oráculo (techo) | 100 % | 100 % | 0 | 66,7 % | 0 % |

El GGUF con esquema JSON acierta la acción óptima en el 94,2 % de los 171 contextos; sin esquema, el 8,2 % de sus respuestas no son válidas. La fila Safetensors es el modo de ranking (`suggest`), medido sin pasar por la generación.

!!! warning "Resultado in-sample, y fallo fuera del entrenamiento"
    Estos 171 contextos se usaron para entrenar el teacher. Sobre 124 contextos fuera del corpus, el top-1 estricto cae al 13,7 %, `STOP` acierta en 7 de los 44 contextos que no necesitan ningún script, y esos 124 contextos también ayudaron a elegir esta versión. Por tanto, la tabla describe sobre todo situaciones ya vistas. Los detalles y los límites están en el [benchmark](benchmark.md).

## Límites que debes conocer

- Una recomendación no valida ni el objetivo ni el alcance de la intervención.
- El benchmark se hizo en un laboratorio controlado, no en encargos reales de clientes.
- `--run` ejecuta de verdad los scripts propuestos. Revisa el comando, el script y el objetivo antes de usarlo.
- Los scripts NSE propios son código ejecutable aportado por el usuario.

## Por dónde seguir

<div class="ph-cards" markdown="1">

<div class="ph-card ph-card--primary" markdown="1">

### Instalar

Python 3.10 como mínimo, PyTorch, y después el entorno y las dependencias. El modelo viene con el repositorio, no con el paquete pip.

[Instalación](installation.md){ .md-button }

</div>

<div class="ph-card ph-card--accent" markdown="1">

### Probar

Un XML de demostración, sin tráfico de red. Tu primera decisión con un solo comando.

[Empezar](quickstart.md){ .md-button }

</div>

<div class="ph-card ph-card--info" markdown="1">

### Entender

Clasificación de candidatos, probabilidades condicionales, benchmarks y límites.

[Sugerencias](guide/suggestions.md){ .md-button }

</div>

</div>

| Página | Para qué |
|---|---|
| [Uso](guide/utilisation.md) | Opciones, formatos de salida, pipes, códigos de salida |
| [MCP y skill de Claude](mcp.md) | Conector de Claude, skill, límites y resolución de problemas |
| [Biblioteca NSE](guide/bibliotheque-nse.md) | Scripts incluidos, scripts propios, actualizaciones |
| [El modelo](modele.md) | Formato de entrada, salida esperada, llama.cpp |
| [Benchmark](benchmark.md) | Cifras, protocolo, límites |
| [Seguridad](guide/securite.md) | Alcance, ejecución, datos |
| [Despliegue](guide/deploiement.md) | Instalación en otra máquina, entornos aislados (air-gapped) |
| [Demostraciones](guide/showcase.md) | Ejemplos reales y GIF |
| [Licencia y enlaces](guide/references.md) | Licencia, fuentes, contacto |

## Apoya el proyecto

El proyecto es libre y no necesitas crear ninguna cuenta. Una estrella, un like o contarnos cómo lo usas ya ayuda mucho.

[:fontawesome-brands-github: Estrella en GitHub](https://github.com/34zY/Phronesis){ .md-button }
[:simple-huggingface: Like a la ficha del modelo](https://huggingface.co/34zY/Phronesis){ .md-button }
[:fontawesome-solid-heart: Patrocinar en GitHub](https://github.com/sponsors/34zY){ .md-button }
[:fontawesome-solid-mug-hot: Invitar a un café](https://buymeacoffee.com/34zy){ .md-button }

Dale una estrella en GitHub, un like a la ficha de Hugging Face, invita a un café o hazte patrocinador: todo suma, y contarnos cómo lo usas todavía más.


## Autor

Proyecto y modelo de **34zY**. Sigue el proyecto en [:fontawesome-brands-github: GitHub](https://github.com/34zY/Phronesis) y consulta la ficha del modelo en [:simple-huggingface: Hugging Face](https://huggingface.co/34zY/Phronesis).
