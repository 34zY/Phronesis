# Biblioteca NSE incluida

Phronesis trae una biblioteca NSE lista para usar en `nse-library/`. Para los usos habituales, no necesitas buscar scripts en otro sitio.

## Contenido

- 619 scripts oficiales de Nmap 7.992 en `scripts/`.
- El `nselib` correspondiente en `nselib/`, que necesitan la mayoría de los scripts.
- 30 añadidos únicos de la comunidad en `community/`, entre ellos hackertarget, vulners, psc4re y scripts personales.
- Las copias completas de las colecciones y los duplicados en `sources/`, para conservar la procedencia. No se cargan automáticamente.
- `catalog.jsonl`, `manifest.json`, `LICENSES/` y `THIRD_PARTY_NOTICES.md`.

## Pool automático

Por defecto, el selector solo propone scripts oficiales cuyas categorías incluyan `safe`, `default`, `discovery`, `version`, `vuln`, `auth` o `info`. Se excluyen los scripts `intrusive`, `brute`, `exploit`, `dos`, `malware`, `fuzzer` y `external`, además de los de la comunidad y los personales.

Para usarlos:

- `--scripts identifiant` fuerza uno o varios scripts concretos.
- `--allow-risky` permite los scripts oficiales intrusive, brute, dos, exploit, malware y fuzzer.
- `--all-scripts` añade los scripts seguros de la comunidad al pool automático.
- `--allow-external` permite los scripts `external`, que envían datos a un tercero.
- Un script personal documentado y seguro se añade automáticamente en cuanto `--personal-dir` apunta a su carpeta. Si no, `--scripts` lo fuerza de forma explícita.

El modelo solo recibe el identificador y la descripción `@output` del script. El pool de candidatos determina lo que puede elegir.

## Prueba con un script de la comunidad

La prueba de abajo fuerza un candidato de la comunidad sobre un estado WordPress. Como solo hay una acción posible, esta prueba comprueba el recorrido completo y la presentación, no la preferencia del modelo. `http-wordpress-info` viene de la colección hackertarget.

```powershell
phronesis --xml examples/community-scan.xml --scripts http-wordpress-info --silent
```

![Selección de un script de la comunidad](../assets/phronesis-community.gif)

`--all-scripts` añade los scripts seguros de la comunidad al pool automático. Aun así, el modelo puede preferir un script oficial o responder `STOP`. Para probar un script concreto de la comunidad, `--scripts` es la vía explícita.

## Licencias

Los scripts oficiales de Nmap están bajo la Nmap Public Source License 0.95. El texto está en `LICENSES/nmap-NPSL.txt`.

Las colecciones de la comunidad conservan sus licencias. Las colecciones sin archivo LICENSE aparecen marcadas como `unlicensed` en `THIRD_PARTY_NOTICES.md`. No se ha comprobado si se pueden redistribuir. Revisa los avisos antes de volver a publicar la biblioteca.

## Verificar la biblioteca

```powershell
python tools/build_nse_library.py --check
```

El comando verifica las huellas SHA-256, el catálogo, que los identificadores sean únicos y la coherencia de `script.db`. No se ejecuta ningún script.

## Reconstruir la biblioteca

La construcción se hace a partir de las colecciones locales, sin red:

```powershell
python tools/build_nse_library.py --source D:\nse-scripts --dest nse-library --update
```

El comando reescribe `catalog.jsonl`, `manifest.json` y `data/nse-catalog.jsonl`. Rechaza un commit oficial inesperado salvo que pases `--allow-commit-mismatch`.

## Uso con Nmap

El wrapper pasa `NMAPDIR` al Nmap que ejecuta el script. No usa `--datadir`, que también sustituiría los archivos de datos de Nmap.

En Windows, Phronesis usa el Nmap del PATH; si pasa por WSL, `NMAPDIR` se convierte en una ruta `/mnt/...`. En ese caso, comprueba que la carpeta se pueda leer desde WSL.

## Actualización de la biblioteca

```powershell
phronesis update-db --check
phronesis update-db --dry-run --source-dir D:\nse-scripts
phronesis update-db --source-dir D:\nse-scripts
phronesis update-db --rollback
```

El comando construye una biblioteca de staging, verifica los hashes y el catálogo, guarda una copia de la versión anterior y después la sustituye. No toca los scripts personales, los templates ni el modelo. No se ejecuta ningún script durante la actualización.

El registro `nseft-sources.json` añade fuentes fijadas (pinned):

```powershell
phronesis update-db --registry nseft-sources.json --source nmap-official --dry-run
phronesis update-db --registry nseft-sources.json --source nmap-official
phronesis update-db --registry nseft-sources.json --source nmap-official-tarball --online --dry-run
phronesis update-db --registry nseft-sources.json --source all
```

- `--source all` reconstruye la biblioteca a partir del registro: puede contener algunos scripts menos que la instalación actual. El número exacto se muestra al final de la actualización.
- Un archivo comprimido solo se acepta si su SHA-256 coincide con el valor fijado en el registro.
- No hay acceso a la red sin un `--online` explícito. `--archive` permite usar un archivo ya descargado.
- Las fuentes sin licencia se incluyen con un aviso y las notas habituales; `--strict-license` las bloquea. `--force` acepta además un archivo comprimido cuyo SHA-256 no esté fijado.
- Si se declara una firma Ed25519, se verifica cuando el módulo `cryptography` está instalado. Si no lo está, la actualización se niega a continuar. El registro incluido no declara ninguna firma: la integridad se basa en el SHA-256 fijado, no en la autenticidad de la fuente.
- `--dry-run` construye y verifica en una carpeta temporal, sin escribir en la biblioteca.
- `--rollback` restaura la última copia de seguridad.

## Scripts personales

Puedes indexar una carpeta personal dedicada con `phronesis index --personal DIR --output FILE` y luego usarla con `phronesis suggest --personal-dir DIR`. Los scripts documentados y seguros se incluyen automáticamente; los demás siguen siendo explícitos. Consulta [Sugerencias y plantillas](suggestions.md).

## Seguridad

Los scripts NSE son código Lua ejecutable. El pool por defecto los limita a scripts oficiales no peligrosos, pero `--scripts`, `--allow-risky` y `--run` siguen siendo acciones explícitas. Revisa siempre el comando y el alcance antes de ejecutar nada.
