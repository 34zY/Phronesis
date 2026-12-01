# Seguridad y alcance

## Ejecución en red

El comportamiento por defecto muestra sugerencias. Aun así, un objetivo indicado sin XML lanza un escaneo básico `-sV`. `--run` lanza además los scripts recomendados. Estos scripts pueden comunicarse con el objetivo y producir efectos propios de su implementación.

Usa el proyecto solo en sistemas y rangos para los que tengas autorización explícita. Revisa el script NSE, sus argumentos y el comando final antes de cualquier ejecución activa.

## Entradas y confianza

- Los identificadores NSE forzados y los objetivos se validan antes de usarlos en un comando.
- Las importaciones de XML tienen un tamaño limitado y rechazan las declaraciones de entidades.
- Los archivos `.nse` se leen como texto. El catálogo no garantiza que sean inofensivos.
- Las descripciones de los scripts son datos no fiables. No pongas secretos en ellas.
- Las salidas del modelo pueden ser erróneas. No son una autorización para ejecutar.

## Templates y scripts personales

Los templates son archivos de datos, sin código. No pueden añadir un script que los filtros de seguridad rechacen.

Los scripts personales son código Lua sin revisar. Se marcan como `personal` y `unreviewed`, se calcula su hash antes de ejecutarlos y solo se incluyen automáticamente si están documentados y son seguros.

`phronesis update-db` no lanza ningún script. Verifica los hashes, guarda una copia de la biblioteca anterior y puede hacer rollback. Sigue siendo posible que una fuente esté comprometida: el registro fijado protege la integridad, no la autenticidad.

## Privacidad

El análisis del XML, la preparación de los candidatos y la inferencia se hacen en local. Ningún script personal se envía a un servicio remoto.

Los registros y los artefactos pueden contener resultados de escaneo sensibles. Revisa su contenido antes de compartirlos.
