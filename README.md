# Marketing Command Center · Community Edition

Local campaign planning, bilingual draft review and measurement. This independent community build has no publishing, cloud or payment integration.

<a id="first-contribution"></a>
## Founding 20 · Tu primera contribución

We recognize the first 20 external volunteers whose meaningful pull requests are merged after manual review. Pick an open task, comment “I’d like to help” and link the issue in your pull request. Use fictional data only.

Reconocemos a las primeras 20 personas externas que colaboren de forma voluntaria y cuyo aporte significativo se integre tras una revisión manual. Elige una tarea abierta, comenta «Quiero ayudar» y enlaza la tarea en tu propuesta de cambios. Usa solo datos ficticios.

[Recognition and badge · Reconocimiento e insignia](FOUNDERS.md) · [Progress · Progreso](CONTRIBUTORS.md)

| Task · Tarea | Estimate · Duración estimada |
| --- | --- |
| [#1 Spanish KPI guide · Guía de métricas](https://github.com/FUNDSEARCHPRO/marketing-command-center/issues/1) | 15–25 min |
| [#2 Keyboard focus · Foco del teclado](https://github.com/FUNDSEARCHPRO/marketing-command-center/issues/2) | 35–60 min |
| [#3 CTR dates · Fechas del CTR](https://github.com/FUNDSEARCHPRO/marketing-command-center/issues/3) | 20–35 min |
| [#4 Review prompts · Mensajes de revisión](https://github.com/FUNDSEARCHPRO/marketing-command-center/issues/4) | 25–40 min |
| [#5 CSV example · Ejemplo CSV](https://github.com/FUNDSEARCHPRO/marketing-command-center/issues/5) | 20–30 min |
| [#6 UTM links · Enlaces UTM](https://github.com/FUNDSEARCHPRO/marketing-command-center/issues/6) | 15–30 min |

### First contribution · Primera contribución

[Choose a first task](CONTRIBUTING.md) in documentation, accessibility, translation or offline tests. No local AI model required. [Read the privacy guide](SECURITY.md) before sharing examples.

[Elige tu primera tarea](CONTRIBUTING.md) de documentación, accesibilidad, traducción o pruebas sin conexión. Puedes participar en español. Usa solo datos ficticios.

[MIT license · Licencia MIT](LICENSE)

## Start on Windows

1. Extract the entire ZIP into a new writable folder outside any synced folder. Keep the web folder beside dashboard.py.
2. With Python 3.12 or later installed, double-click START-COMMUNITY.cmd. No additional packages or model downloads are needed. Alternatively run `python -B dashboard.py` in this folder.
3. Keep the terminal open. If the browser does not open, use the session link shown in that terminal. Treat the link as private. Close with Ctrl+C.

The first launch creates community-data with a new SQLite database. Five fictional pilot campaigns and 60 editable-status tasks start on launch day. No measured performance is preloaded. The interface is English. Drafts support English and Spanish.

## Try one assignment

Open Content queue and select Summary. Put verified public facts in the brief. The separate source note is for the human reviewer and stays out of model prompts. Enter both fields, queue the assignment, then start the queue. Select the row and expand Edit draft and re-review. Complete both languages, submit, start the queue again and select the new row. Manual mode checks structure and potential sensitive text only. Read the source, verify claims and translation, and confirm rights before attesting. Approval enables a local JSON export. Nothing is sent. Editing creates a separate assignment with a new approval requirement.

For KPI calculation use a brief such as `{"impressions":800,"clicks":40,"leads":4}` with a separate evidence note. The calculator returns 5% CTR and 10% click-to-lead. A zero denominator leaves the rate unavailable. Code drafts are inert text.

## Plan and measure

- Overview uses four goal cards and a separate community snapshot. The task calendar filters by division and due status. Add campaigns with dates, objectives and calls to action. Build UTM links without opening them. Register asset metadata and rights without uploading a file.
- Performance accepts CSV up to 200,000 bytes and 1,000 rows with header `brand,metric,start,end,channel,language,value,source`. Use ISO dates. Language is all, en, es or unknown. Overlapping periods in the same series reject the entire import.
- Use services, product, shop or editorial with impressions, clicks, leads, orders or revenue. For community, use members or contributors with equal start and end dates. Only the latest community snapshot counts. Other cards use fully contained periods in the last 30 days with channel and language both all. CTR requires identical periods. Blank values mean unavailable.
- AI & settings creates manual database backups. To restore, stop the app, preserve the current community-data folder separately and copy a trusted backup from this edition as community-data/community.sqlite3 in a fresh extraction. Approved exports are separate. Model console output is discarded. Never import a production database.

## Optional local models

Use START-WITH-LOCAL-AI.cmd with Python Tk, your own trusted llama-server executable and two different existing local GGUF instruction models. Choose the writer first and reviewer second. The executable must support LLAMA_API_KEY, --offline, --no-webui and --no-warmup. Use Browse for each file and press Start. The app keeps the choices for this process only. Windows may remember recent file locations. The default launcher works without them. Close competing inference jobs first. The executable must support key authentication and run from a local fixed drive on Windows. CPU inference can take several minutes and needs free memory. No models are included.

Advanced users can set process-local MCC_CE_SERVER, MCC_CE_WRITER and MCC_CE_REVIEW to absolute local paths, plus MCC_CE_ALTERNATE for an optional fallback writer. Run dashboard.py in that session. Never commit these values. Automatic mode tries the writer, optional alternate and then a worksheet if generation fails. A failed critique blocks approval. Inspect the run history and revise. Automated checks never establish factual accuracy.

## Inicio rápido

Extrae el ZIP en una carpeta nueva y privada. Con Python 3.12 o posterior, abre START-COMMUNITY.cmd. Mantén abierta la consola y pulsa Ctrl+C para cerrar. No compartas el enlace de sesión. No necesitas instalar modelos.

En Content queue elige Summary, escribe un ejemplo ficticio y su fuente, pulsa Queue assignment y después Start queue. Selecciona la fila y abre Edit draft and re-review. Completa ambos idiomas, envía la revisión y vuelve a iniciar la cola. Revisa la nueva fila antes de aprobarla. La exportación guarda un archivo local. Nada se publica.

En AI & settings puedes crear una copia de seguridad. Los datos locales no están cifrados. Usa solo información pública o ficticia.

## Contributing · Colaboración

Run `python -B test_community.py` in the extracted directory. Try keyboard navigation, improve translations or add fictional test cases. See SECURITY.md. All merges require manual review.

Ejecuta las pruebas con datos ficticios. Puedes mejorar la navegación por teclado o las traducciones. Todas las contribuciones requieren revisión manual.


### Sample CSV import

Copy this fictional example into a `.csv` file and import it from Performance to try the flow:

```csv
brand,metric,start,end,channel,language,value,source
services,impressions,2026-01-01,2026-01-31,organic,en,800,fictional-example
services,clicks,2026-01-01,2026-01-31,organic,en,40,fictional-example
```

Adjust the dates to the period you want to measure, keeping them in ISO format (`YYYY-MM-DD`). Importing the same series again with an overlapping period will reject the entire import, so change the dates or remove the earlier rows before re-importing.

### Importación CSV de ejemplo

Copia este ejemplo ficticio en un archivo `.csv` e impórtalo desde Performance para probar el flujo:

```csv
brand,metric,start,end,channel,language,value,source
services,impressions,2026-01-01,2026-01-31,organic,es,800,ejemplo-ficticio
services,clicks,2026-01-01,2026-01-31,organic,es,40,ejemplo-ficticio
```

Ajusta las fechas al periodo que quieras medir, manteniendo el formato ISO (`YYYY-MM-DD`). Si importas la misma serie otra vez con un periodo que se solapa, se rechazará toda la importación, así que cambia las fechas o elimina las filas anteriores antes de volver a importar.
