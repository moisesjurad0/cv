<div align="center">

<img src="docs/logo.svg" width="96" alt="marca de cv">

# cv

**Dos versiones de un mismo CV, desde un solo archivo de datos.**
Un CV de una página A4 y una versión larga al estilo de LinkedIn, ambas construidas con Jekyll y publicadas con GitHub Pages a partir del mismo YAML.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Jekyll](https://img.shields.io/badge/Jekyll-GitHub%20Pages-CC0000.svg)](https://jekyllrb.com)
[![Site](https://github.com/moisesjurad0/cv/actions/workflows/site.yml/badge.svg)](https://github.com/moisesjurad0/cv/actions/workflows/site.yml)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[English](README.md) | Español

</div>

---

## Por qué

Un CV que vive en dos lugares se desalinea: la página dice una cosa, el perfil de LinkedIn otra, y nadie recuerda cuál es la correcta. Aquí cada texto vive una sola vez, en `_data/profile.yml`, con la forma del editor de LinkedIn. El CV de una página y la versión larga son dos vistas de ese archivo.

> Una sola fuente de verdad, dos hojas. Para cambiar un texto, editas un registro.

## Cómo funciona

```mermaid
flowchart LR
    P["_data/profile.yml<br/>la única fuente"] --> L["/cv/linkedin-version/<br/>versión larga<br/>todos los campos"]
    P --> S["/cv/<br/>una página A4<br/>bloques elegidos por id"]
    C["_data/cv.yml<br/>diseño de la página"] --> S
    F["/cv/full/<br/>dirección antigua"] -. redirect, meta refresh .-> L
```

`cv.yml` es solo una lista de ids de bloques de `profile.yml`; un bloque puede llevar un `short:` que reemplaza su texto en la hoja de una página. Los datos largos nunca leen `cv.yml` ni ningún `short:`.

| Versión | URL | Qué es |
|---|---|---|
| Una página (A4, la predeterminada) | `/cv/` | construida con referencias a bloques de los datos completos |
| Versión larga (versión LinkedIn) | `/cv/linkedin-version/` (y `/print`) | todos los campos, con contador de caracteres y botón Copiar |

## Inicio rápido

Necesita Python 3 (Node para dos pruebas; Ruby solo para la compilación real, que ejecuta CI).

```bash
python -m pip install -r tools/requirements.txt
python -I tools/check_profile.py          # esquema, límites, referencias del CV de una página; sale con 1 si hay un problema
python -m pytest tools/tests -q           # genera el sitio sin conexión, sin Ruby
bundle exec jekyll serve                  # opcional: la compilación real; luego imprime /cv/ a PDF
```

La versión de una página debe imprimirse en exactamente una hoja A4: imprime `/cv/` a PDF después de cada cambio que modifique su texto.

## Preguntas frecuentes

**¿Recoge algún dato?**
No hay analítica ni formularios. Las páginas cargan las fuentes Outfit e Inter desde Google Fonts (`_includes/fonts.html`); el resto se sirve desde este sitio.

**¿Qué es el CV documentado?**
Una tercera versión: el CV de una página seguido de documentos de respaldo. Se publica solo como datos cifrados y cada destinatario recibe un enlace secreto que puede vencer o revocarse. Ver [docs/documented-cv.md](docs/documented-cv.md).

**¿Sigue el tema del sistema?**
Sí: claro u oscuro en pantalla, y siempre blanco en papel. Ver [docs/guide.md](docs/guide.md#look).

**¿Cuándo no conviene usarlo?**
Si solo necesitas un CV y ningún texto para pegar en LinkedIn, un documento simple es más fácil. Este repositorio contiene el CV de una persona: el contenido es suyo, así que puedes bifurcar el código, no el texto.

## Documentación

Los documentos están en inglés.

- [docs/design/overview.md](docs/design/overview.md): objetivos, requisitos, arquitectura, modos de fallo, cómo se prueba
- [docs/adr/](docs/adr/): por qué está construido así (0001 a 0005)
- [docs/guide.md](docs/guide.md): dónde vive el contenido, verificaciones, aspecto, pipeline
- [docs/documented-cv.md](docs/documented-cv.md): los enlaces privados cifrados
- [CONTRIBUTING](CONTRIBUTING.md) · [SECURITY](SECURITY.md) · [CHANGELOG](CHANGELOG.md)

## Contribuir

Los issues y pull requests que mejoren el código, las verificaciones o los documentos son bienvenidos. Lee antes [CONTRIBUTING.md](CONTRIBUTING.md).

## Sobre el autor

**Moises Jurado** es ingeniero de Python, backend y DevOps. Este es su CV, construido como código para que se pruebe como código.

[![LinkedIn](https://img.shields.io/badge/LinkedIn-moisesjurad0-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/moisesjurad0/)
[![Credly](https://img.shields.io/badge/Credly-certifications-FF6B00?logo=credly&logoColor=white)](https://www.credly.com/users/moisesjurad0)
[![GitHub](https://img.shields.io/badge/GitHub-moisesjurad0-181717?logo=github&logoColor=white)](https://github.com/moisesjurad0)

**También del mismo autor:** [design-and-ship](https://github.com/moisesjurad0/design-and-ship) · [panoptic-board](https://github.com/moisesjurad0/panoptic-board) · [portafolio](https://github.com/moisesjurad0/moisesjurad0.github.io)

## Licencia

Código: [MIT](LICENSE) © Moises Jurado. El contenido del CV es del autor y no está cubierto por ella.
