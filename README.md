# CEM_InventorMCP

El servidor MCP de Inventor de Cemengal: Claude modela piezas paramétricas en el Autodesk Inventor que usted ya tiene
abierto, por COM, con todas las medidas en milímetros. Nunca arranca Inventor, y solo guarda cuando usted lo pide y en la ruta
que da.

Son tres piezas, y la segunda y la tercera van en su equipo:

1. **El servicio**, junto a CEM_API en el servidor: comprueba su cuenta y su rol, y lleva cada llamada a su propio Inventor.
2. **El conector**, junto a Inventor: une el Inventor abierto en su equipo al servicio.
3. **El puente**, que arranca Claude: lleva sus llamadas al servicio con la sesión que usted inició.

## Instalar en su equipo

Hace falta Windows, Autodesk Inventor, Python 3.12 o posterior, y los repos `CEM_PythonExtended` y `CEM_CSharpExtended` en su
sitio junto a `CEM_IA`, con `CEM_CSharpExtended.SignIn` compilado.

`<CEM_PythonExtended>` es la carpeta de ese repo en su equipo; la da `tools/workspace/repos.json`, en la raíz de Cemengal.

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -e "<CEM_PythonExtended>\software_mcp[desktop]" -e ".[dev]"
```

`cem-mcp-service`, el núcleo común, no está en PyPI y por eso no se declara como dependencia. Repita la segunda orden cuando
un `git pull` cambie `pyproject.toml`.

La ventana de inicio de sesión de CEM se instala una vez por equipo, y sirve a todos los conectores:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<CEM_PythonExtended>\software_mcp\install_sign_in.ps1"
```

Si termina con un error, dice por qué. Si falta compilar la ventana, da la orden para hacerlo.

El acceso directo del conector, en el menú Inicio, desde la carpeta de este repo:

```powershell
$link = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath("Programs")) "CEM_InventorMCP.lnk"))
$link.TargetPath = "$PWD\.venv\Scripts\python.exe"
$link.Arguments = "-P -m cem_inventor_mcp --transport connector"
$link.WorkingDirectory = $HOME
$link.WindowStyle = 7
$link.Save()
```

`-P` hace que Python no busque código en la carpeta desde la que arranca: póngalo siempre que arranque el programa a mano.
`WindowStyle = 7` deja minimizada la ventana del conector; lo que tiene que decirle sale en un diálogo.

## Usarlo

1. Abra Inventor.
2. Abra el conector, **CEM_InventorMCP** en el menú Inicio. Si no hay sesión, se abre la ventana de inicio de sesión de CEM;
   después dice qué Inventor ha unido.
3. En Claude, use la entrada de `.mcp.json` que toque:

| Entrada | Qué es | Cuenta |
|---|---|---|
| `cem-inventormcp` | El servicio, por la VPN (`https://vpn.cemengal.app/inventor/mcp`) | La suya: las herramientas de su rol |
| `cem-inventormcp-local` | Un servicio en este equipo (`http://localhost:7448/inventor/mcp`), para desarrollo | La suya |
| `cem-inventormcp-default` | El Inventor de este equipo, sin servicio ni conector | Ninguna: solo lectura |

Claude llama primero a `connect`. Con Inventor abierto en varios equipos, `inventor_sessions` los lista y
`inventor_use_session` elige uno; una llamada nunca salta a otro.

Cada Inventor abierto tiene su propia transacción y sus propias variables de `execute_python`. Son **del Inventor, no de la
cuenta**: si otra persona inicia sesión en ese equipo con Inventor y el conector aún abiertos, encuentra la transacción abierta
y, si es Admin, las variables. Antes de cambiar de cuenta o de cerrar el conector, pida a Claude que confirme su transacción
(`commit`) o la deshaga (`abort`).

Con **dos Inventor abiertos en el mismo equipo**, solo se ofrece el que se identifica sin duda. El conector lo dice en su
ventana, y cada cambio dice a qué documento fue.

### Abrir el conector otra vez

El acceso directo hace de botón: con el conector ya abierto, no abre otro.

| El conector | Al abrir el acceso directo |
|---|---|
| Cerrado | Se abre y une su Inventor; sin sesión, sale la ventana de inicio de sesión. Si la cancela, se cierra |
| Abierto, sin conectar | Dice por qué, y deja iniciar sesión o cerrarlo |
| Conectado | Enseña el Inventor unido y pregunta si cierra la conexión |

- **Cerrar la conexión así** espera a la orden en marcha, 60 s como mucho, y borra la sesión guardada. **Cerrar su ventana**
  conserva la sesión. De las dos maneras, su Inventor deja de ofrecerse.
- **La ventana de inicio de sesión solo sale al abrir el acceso directo.** Si la sesión caduca, el conector lo dice en su
  ventana y espera.

## Roles

| Rol | Herramientas |
|---|---|
| Lector | `connect`, `status`, `inspect`, `list_edges`, `list_faces`, `list_features`, `get_parameters`, `find_edge`, `find_face` |
| Editor | Las de Lector y: `create_part`, `create_sketch`, `draw_rectangle`, `draw_circle`, `draw_line`, `draw_polygon`, `draw_closed_profile`, `extrude`, `revolve`, `fillet`, `chamfer`, `hole`, `hole_linear`, `circular_pattern`, `delete_feature`, `suppress_feature`, `set_sheet_metal_thickness`, `sheet_metal_face`, `flange`, `sheet_metal_cut`, `set_parameter`, `add_parameter`, `transaction`, `save_document`, `export_document` |
| Admin | Las de Editor y: `execute_python` |

`execute_python` es la salida de emergencia (*escape hatch*): corre cualquier código Python, sin restricciones, con los permisos
del usuario de Windows que tiene Inventor abierto. Por eso es solo de un Admin, solo en un Inventor de su propia cuenta, y
nunca en el modo sin cuenta.

El rol de cada herramienta está en `cem_inventor_mcp/tools.py`, y `tests/test_roles.py` fija esta lista. Su código, su
descripción y sus parámetros están en `src/server.py` y `src/inventor_api.py`.

## Arrancar el servicio

En el servidor, desde Git Bash (`--stop` lo para; Ctrl-C también):

```bash
server/run_service.sh
```

Escucha solo en `127.0.0.1:7448` y sirve `/inventor/mcp` y `/inventor/connect`, que CEM_APIProxy publica por la VPN. No
necesita Inventor.

## Probar

```powershell
.venv\Scripts\python.exe -m pytest
```

La batería no necesita Inventor ni red. `live_test.py` es el banco con un Inventor de verdad, y se corre a mano.

Los registros van a `%TEMP%\Cemengal\InventorMCP\`, que se limpia solo.

**Nunca use `win32com.client.gencache.EnsureDispatch`** en un script contra este mismo Python: la caché `gen_py` que genera
rompe `GetActiveObject`. Si ocurre, borre `%LOCALAPPDATA%\Temp\gen_py`.

## Habilidades

`skills/` trae dos [Agent Skills](https://code.claude.com/docs/en/skills) de upstream: `inventor-modeling` (cómo modelar y las
particularidades de la API de Inventor 2026) e `inventor-din-parts` (recetas de piezas DIN e ISO). Lo demás que se sabe de esa
API está en `inventor-api-notes.md`, en la caja CEM_InventorMCP de la plataforma (`AGENTS.md`).

## Origen y licencia

Parte de [inventor-mcp](https://github.com/NeonGlay/inventor-mcp), de NeonGlay; los cambios de Cemengal en su código van
marcados con `# Cemengal`. Licencia MIT ([LICENSE](LICENSE)). Autodesk e Inventor son marcas de Autodesk, Inc., que no respalda
este proyecto ni está afiliada a él.
