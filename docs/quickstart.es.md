# Primeros pasos

Bastan tres comandos para ver cómo Phronesis elige un script a partir de un XML de demostración, sin tráfico de red.

!!! info "Antes de empezar"
    Necesitas tener instalados Python 3.10 como mínimo (probado con 3.11), PyTorch y las dependencias. Si aún no lo has hecho, sigue [la instalación](installation.md).

## 1. Primera prueba sin conexión

```powershell
phronesis --xml examples/quickstart-scan.xml --top 8
```

Phronesis lee lo que el escaneo ya sabe, elige como mucho un script por puerto, o responde `STOP`, y muestra el comando de Nmap correspondiente. `--top 8` limita la lista de candidatos que se envía al modelo.

!!! warning "No se ejecuta nada"
    Por defecto, el comando solo muestra una propuesta. No se lanza ningún script NSE. `--run` sí ejecuta de verdad los scripts elegidos.

## 2. Analiza tu propio escaneo

=== "XML existente"

    ```powershell
    phronesis --xml chemin\vers\scan.xml --top 8
    ```

    El resultado muestra el script elegido y el comando de Nmap listo para copiar.

=== "Desde un pipe"

    ```powershell
    nmap -Pn -sV -oX - 10.10.10.5 | phronesis
    ```

    `-oX -` es obligatorio para que Nmap escriba el XML en la salida estándar. `phronesis` muestra una línea por puerto.

=== "Escaneo directo"

    ```powershell
    phronesis 10.10.10.5 -p 80,443
    ```

    Esta forma lanza un reconocimiento `-sV` y después pide una decisión por puerto. En Windows, Phronesis usa el Nmap que haya en el PATH y, si no lo encuentra, recurre a WSL. Úsala solo sobre un objetivo autorizado.

## 3. Elige el formato de salida

```powershell
phronesis --xml scan.xml --format jsonl   # un objet JSON par décision
phronesis --xml scan.xml --table          # tableau lisible
phronesis --xml scan.xml --commands       # commandes Nmap seules
```

Estas salidas sirven para conectar Phronesis con un script de orquestación.

## 4. Ver la clasificación completa

El modo por defecto devuelve una acción. `suggest` puntúa cada candidato y muestra las probabilidades:

```powershell
phronesis suggest --xml examples/quickstart-scan.xml --top-k 5
```

En modo texto, cada línea da el puesto, el script y una probabilidad condicionada a la lista que has pasado. `--explain` añade los motivos cuando un template ha modificado la puntuación. `--format jsonl` añade la puntuación bruta y el campo `calibrated`, que vale `false` mientras no se haga la calibración sobre contextos fuera del entrenamiento.

!!! tip "Para ir más allá"
    [Sugerencias y plantillas](guide/suggestions.md) explica los perfiles, los umbrales y las reglas personalizadas. [Biblioteca NSE](guide/bibliotheque-nse.md) explica cómo añadir tus scripts y actualizar la base.

## Todos los casos de uso

| Caso | Comando | Qué hace |
|---|---|---|
| XML existente | `phronesis --xml scan.xml` | Una decisión por puerto |
| Desde un XML guardado | `cat scan.xml` y luego `phronesis` (pipe, ver más abajo) | Lee el XML desde la entrada estándar |
| Desde Nmap | `nmap -Pn -sV -oX -` y luego `phronesis` (pipe) | Encadena el escaneo y la decisión |
| Reconocimiento y elección | `phronesis 10.10.10.5 -p 80,443` | Lanza `-sV` y luego propone un script |
| Ejecución real | `phronesis --xml scan.xml --run` | Ejecuta los scripts elegidos |
| Clasificación | `phronesis suggest --xml scan.xml --top-k 5` | Puntúa los candidatos y muestra las probabilidades |
| Clasificación completa | `phronesis suggest --xml scan.xml --all-candidates` | Puntúa todo el pool, sin el límite del prefiltro |
| Salida para máquinas | `phronesis --xml scan.xml --format jsonl` | Un objeto JSON por decisión |
| Tabla legible | `phronesis --xml scan.xml --table` | Salida en columnas |
| Solo comandos | `phronesis --xml scan.xml --commands` | Sin decisión, solo los comandos de Nmap |
| Catálogo | `phronesis --catalog` | Lista la biblioteca NSE |
| Integridad | `phronesis update-db --check` | Verifica la biblioteca local |
| Actualización simulada | `phronesis update-db --dry-run --source-dir D:\nse-scripts` | Prepara la actualización sin escribir nada |
| Scripts propios | `phronesis --xml scan.xml --personal-dir .\mes-scripts` | Incluye los scripts documentados y seguros |
| Índice propio | `phronesis index --personal .\mes-scripts --output .\mes-scripts\catalog.jsonl` | Escribe el catálogo de tus scripts |
| Templates | `phronesis suggest --xml scan.xml --templates templates` | Aplica tus reglas de boost, exclusión y adición |
| Sin templates | `phronesis --xml scan.xml --no-templates` | Ignora todos los templates |
| Perfil | `phronesis --xml scan.xml --profile templates\example-profile.yaml` | Carga valores por defecto |
| Versión | `phronesis --version` | Muestra la versión |

Las dos formas con pipe, tal cual se escriben:

```bash
cat scan.xml | phronesis
nmap -Pn -sV -oX - 10.10.10.5 | phronesis
```

En PowerShell también funciona `Get-Content scan.xml | phronesis`.

Algunas combinaciones útiles:

```powershell
# Les 5 meilleurs candidats, avec les raisons issues des templates
phronesis suggest --xml scan.xml --templates templates --top-k 5 --explain

# Tout le pool, en JSON, pour un script d'orchestration
phronesis suggest --xml scan.xml --all-candidates --format jsonl > decisions.jsonl

# Scripts persos, classement restreint aux scripts sûrs
phronesis suggest --xml scan.xml --personal-dir .\mes-scripts --top-k 3

# Mode une action, exécution comprise, sur une cible autorisée uniquement
phronesis 10.10.10.5 -p 80,443 --run
```

!!! danger "Tráfico real"
    `phronesis 10.10.10.5` y `--run` envían tráfico y ejecutan scripts NSE. Los comandos `--xml`, `cat ... | phronesis` y `phronesis --catalog` trabajan sin conexión, sin tráfico.

## Resumen

| Comando | Efecto |
|---|---|
| `phronesis --xml scan.xml` | Una decisión por puerto, solo se muestra |
| `phronesis --xml scan.xml --run` | Ejecuta los scripts elegidos |
| `phronesis suggest --xml scan.xml --top-k 5` | Clasificación de candidatos con probabilidades |
| `phronesis --catalog` | Lista la biblioteca NSE |
| `phronesis update-db --check` | Verifica la integridad de la biblioteca local, sin modificarla |

!!! danger "Alcance y autorización"
    Phronesis no comprueba ni el objetivo ni tu autorización. `--run` y el escaneo directo envían tráfico real. Revisa el objetivo, el comando y el alcance antes de ejecutar nada.
