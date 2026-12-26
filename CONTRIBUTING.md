# Your first contribution · Tu primera contribución

You can contribute in English or Spanish. The default setup needs only Python 3.12 or newer and a browser. No paid service or AI model is required.

Puedes participar en español o inglés. Para probar la aplicación básica solo necesitas Python 3.12 o posterior y un navegador. Usa datos ficticios.

## Pick a task · Elige una tarea

| Area | First task | Evidence |
| --- | --- | --- |
| Documentation · Documentación | Follow the Spanish quick start from a fresh extraction. Clarify one confusing step. | Identify the step and show the revised wording. |
| Accessibility · Accesibilidad | Use Tab and Enter to select a row in Content queue. Check focus after the list refreshes. | Give the browser, keys used, expected focus and actual focus. |
| Language · Idiomas | Check whether the review instructions make sense for KPI calculations and code drafts. | Suggest wording for each task in English and Spanish. |
| Tests · Pruebas | Add a test for clicks and impressions from different periods. | Show that the rate appears only when periods match. |

Puedes revisar la guía de inicio, probar la navegación con teclado, mejorar los textos de revisión o añadir una prueba de períodos distintos. Explica qué esperabas y qué ocurrió.

## Your first pull request · Tu primera propuesta

1. Check [issues](https://github.com/FUNDSEARCHPRO/marketing-command-center/issues) and [open changes](https://github.com/FUNDSEARCHPRO/marketing-command-center/pulls) for related work. Include steps, expected behavior and actual behavior when reporting a bug.
2. Fork the project and create a branch from main. Keep each change focused. For documentation, preview the text and verify links and instructions.
3. For code changes, run the following commands from the project folder. Tests use temporary data. Stop the dashboard with Ctrl+C.

    ```sh
    python -B test_community.py
    python -B dashboard.py
    ```

4. Try the affected workflow. For a quick check, queue a KPI calculation with `{"impressions":800,"clicks":40,"leads":4}` and source note “Fictional counts”. Start the queue. Expect 5% CTR, 10% click-to-lead and a human review requirement.
5. Review the full diff. The project uses an allowlist in .gitignore. Add a narrow exception for each new source file. Read [SECURITY.md](SECURITY.md) before sharing examples.
6. Open a pull request to main. Describe the change, verification steps and any limitations. A maintainer reviews changes manually. Leave automatic merging off.

Revisa las propuestas abiertas. Crea una rama en tu copia del proyecto y limita los cambios a una tarea. Para cambios de código, ejecuta las pruebas anteriores. Con los datos del ejemplo, comprueba que aparezcan un 5% de clics y un 10% de conversión de clics a contactos. Revisa las diferencias antes de abrir una propuesta dirigida a main. Explica las pruebas y sus límites. La revisión es manual.

## Privacy · Privacidad

Report sensitive findings privately. Exclude customer records, local paths, credentials, screenshots of real work, generated exports and model settings. Never execute generated code.

Comunica los problemas sensibles en privado. Excluye datos reales, rutas locales, credenciales, capturas privadas, exportaciones y configuraciones de modelos. Nunca ejecutes código generado.

[MIT license · Licencia MIT](LICENSE)
