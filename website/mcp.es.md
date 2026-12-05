# MCP y skill de Claude

MCP (Model Context Protocol) es un protocolo que permite a un cliente de IA llamar a herramientas de otro programa. Este servidor local stdio permite a Claude pedir a Phronesis que ordene scripts NSE a partir de un XML de Nmap existente. Devuelve sugerencias y un comando impreso, sin ejecutar Nmap ni generar tráfico de escaneo.

Única herramienta: `suggest_scripts(xml, top_k=5, personal_dir=None)`; `xml` es el texto XML, no una ruta de archivo.

## Instalación y prueba rápida

Desde la raíz del repositorio, usa un entorno Python en el que Phronesis ya funcione; consulta [Instalación](installation.md). Instala `mcp` en ese mismo entorno y comprueba el servidor:

```bash
python -m pip install mcp
python -m py_compile integrations/mcp/phronesis_mcp.py
python -m pytest tests/test_mcp_suggest.py
```

Inicia manualmente el servidor stdio:

```bash
python integrations/mcp/phronesis_mcp.py
```

Es normal que espere a un cliente por stdin; termina esta prueba manual con Ctrl+C antes de conectar Claude. El cliente inicia su propio proceso servidor.

## Conectar Claude

### Claude Code: `.mcp.json` del proyecto

Guarda este archivo en la raíz del repositorio e inicia Claude Code desde ahí. `python` debe apuntar al entorno con `mcp`. Claude Code expande la variable de entorno; el valor vacío por defecto permite usarlo sin scripts personales, pero se rechazará cualquier `personal_dir` proporcionado.

```json
{
  "mcpServers": {
    "phronesis": {
      "command": "python",
      "args": [
        "integrations/mcp/phronesis_mcp.py"
      ],
      "env": {
        "PHRONESIS_PERSONAL_ROOT": "${PHRONESIS_PERSONAL_ROOT:-}",
        "PHRONESIS_DEVICE": "cpu"
      }
    }
  }
}
```

### Claude Code: línea de comandos

Alternativa a editar `.mcp.json`, verificada con `claude mcp add --help` en Claude Code 2.1.333. Escribe la configuración del proyecto; ejecútala solo si quieres registrar el conector. Si `PHRONESIS_PERSONAL_ROOT` está definida antes de iniciar Claude, el servidor la hereda.

```bash
claude mcp add --transport stdio --scope project phronesis --env PHRONESIS_DEVICE=cpu -- python integrations/mcp/phronesis_mcp.py
```

### Claude Desktop

Abre Settings > Developer > Edit Config. En Windows, el archivo es `%APPDATA%\Claude\claude_desktop_config.json`; en macOS, `~/Library/Application Support/Claude/claude_desktop_config.json`. Integra esta entrada en `mcpServers`, sustituye todas las rutas de ejemplo y reinicia Desktop por completo. El intérprete debe tener `mcp`; `PHRONESIS_PERSONAL_ROOT` debe ser un directorio padre existente de las carpetas de scripts personales.

```json
{
  "mcpServers": {
    "phronesis": {
      "command": "C:\\CHEMIN\\VERS\\python.exe",
      "args": [
        "C:\\CHEMIN\\VERS\\phronesis-nmap-selector\\dev\\integrations\\mcp\\phronesis_mcp.py"
      ],
      "env": {
        "PHRONESIS_PERSONAL_ROOT": "C:\\CHEMIN\\VERS\\nse-personnels",
        "PHRONESIS_DEVICE": "cpu"
      }
    }
  }
}
```

## Instalar el skill

Copia toda la carpeta `integrations/claude/phronesis/` a `~/.claude/skills/phronesis/` para todos tus proyectos de Claude Code, o a `.claude/skills/phronesis/` en la raíz de un proyecto para usarla solo allí. Debe quedar un archivo `SKILL.md` dentro de esa carpeta. Estas ubicaciones son de Claude Code; la carga del skill en Desktop no se ha probado en esta versión.

El skill exige autorización explícita para cada comando Nmap propuesto antes de ejecutarlo. Instalar el conector no instala el skill.

## Ejemplo

Con los dos scripts de demostración de `tests/test_mcp_suggest.py` instalados en `my-nse` bajo la raíz configurada, pide:

```text
Lee examples/quickstart-scan.xml y envía su contenido XML a suggest_scripts con top_k=6 y personal_dir="my-nse". Muestra el ranking, las fuentes y el comando exacto devuelto. No ejecutes Nmap.
```

Referencia CPU esperada para 443/tcp HTTPS, con probabilidades redondeadas a tres decimales:

| Script | Probabilidad | Fuente |
|---|---|---|
| `http-title` | 0.291 | `official` |
| `http-server-header` | 0.198 | `official` |
| `http-methods` | 0.182 | `official` |
| `http-internal-admin-panel` | 0.157 | `personal` |
| `http-robots.txt` | 0.066 | `official` |
| `http-aspnet-debug` | 0.051 | `official` |

Propuesta impresa, no una instrucción de ejecución:

```text
nmap -Pn -sV -p 443 --script http-title 192.0.2.10
```

Claude debe indicar que no se ha ejecutado nada. Las probabilidades comparan candidatos; no son confianza calibrada. Los valores con GPU pueden variar ligeramente. `my-nse` es una configuración de demostración, no una carpeta incluida en la raíz del repositorio; omite `personal_dir` si no tienes scripts personales.

## Alcance y configuración

- Límite XML: 2 MiB (2 097 152 bytes UTF-8); timeout del subproceso: 120 s.
- `top_k`: entero entre 1 y 14, por defecto 5; máximo de 14 candidatos por puerto.
- La herramienta devuelve `results` con host, puerto, protocolo, servicio, ranking y comando; `command` puede ser `null` cuando el CLI no propone un comando.
- No escanea, no ejecuta NSE, no acepta una ruta de archivo XML ni lee scripts personales fuera de la raíz configurada.

| Variable | Función / valor por defecto |
|---|---|
| `PHRONESIS_PERSONAL_ROOT` | Raíz permitida para `personal_dir`; si no se define, se rechaza. Las rutas personales relativas se resuelven bajo ella; se rechazan las que queden fuera tras resolverlas. |
| `PHRONESIS_CLI` | Ejecutable CLI o ruta `.py`; por defecto: `nmap_select.py` del repositorio. |
| `PHRONESIS_PYTHON` | Solo para un CLI `.py`: `.venv-grpo/Scripts/python.exe` del repositorio si existe esa ruta de Windows; si no, el intérprete del servidor. |
| `PHRONESIS_DEVICE` | Se pasa a `--device`; si no se define, decide el CLI. Usa `cpu` para comparar con la referencia. |

Nota sobre el código: el comentario inicial del servidor indica que se usa el intérprete actual por defecto; `_cli_command()` en realidad prefiere el venv del repositorio, como se describe arriba.

## Resolución de problemas

- `ModuleNotFoundError: mcp`: instala `mcp` con el intérprete del conector; puedes seleccionar otro intérprete de Phronesis mediante `PHRONESIS_PYTHON`.
- `personal_dir` rechazado: revisa la variable raíz del servidor, la existencia de la carpeta y su ubicación resuelta; no pruebes otras rutas externas para eludir el rechazo.
- Diferencias CPU/GPU: fija `PHRONESIS_DEVICE=cpu` y revisa `PHRONESIS_PYTHON` antes de comparar puntuaciones.
- El servidor no arranca: revisa Python, la ruta del script, el JSON y los registros del cliente; inícialo manualmente con el mismo intérprete. Esperar en silencio por stdin no es un fallo de arranque.

## Verificación y fuentes

Verificado localmente: Python 3.11.9, `mcp` 2.3.0, inicialización stdio y descubrimiento de la única herramienta, compilación y 7 pruebas superadas. La sintaxis de registro de Claude Code se comprobó con `--help`; no se registró ningún conector. El comando de instalación se comprobó con `--help`, ya que `mcp` estaba instalado.

Conexión de Claude Desktop y carga del skill, MCP 1.x, instalación de dependencias en un entorno nuevo y salida GPU: no probados en esta versión.

Fuentes: `integrations/mcp/phronesis_mcp.py`, `integrations/claude/phronesis/SKILL.md`, `tests/test_mcp_suggest.py`; instrucciones oficiales de los clientes:

- [Claude Code MCP](https://code.claude.com/docs/en/mcp)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude Desktop MCP](https://modelcontextprotocol.io/docs/develop/connect-local-servers)
