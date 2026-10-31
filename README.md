# compas_brep

[![Github Actions Build Status](https://github.com/gramaziokohler/compas_brep/actions/workflows/build.yml/badge.svg)](https://github.com/gramaziokohler/compas_brep/actions)
[![License](https://img.shields.io/github/license/gramaziokohler/compas_brep)](https://pypi.python.org/pypi/compas-brep)
[![PyPI Package latest release](https://img.shields.io/pypi/v/compas-brep)](https://pypi.python.org/pypi/compas-brep)
[![OCP versions](https://img.shields.io/badge/OCP-7.8%20%7C%207.9%20%7C%208.x-blue)](https://github.com/CadQuery/OCP)
[![Made with COMPAS](https://compas.dev/badge.svg)](https://compas.dev/#/)

A unified Brep wrapper for the [COMPAS](https://github.com/compas-dev/compas) framework with pluggable OCC and Rhino backends. See [Motivation](https://gramaziokohler.github.io/compas_brep/motivation/) for why.

Provides a single `Brep` class with a stable public interface. The backend (OCC or Rhino) is selected automatically at runtime based on what is importable — see [Architecture](https://gramaziokohler.github.io/compas_brep/architecture/). All inputs and outputs are COMPAS types — never backend types.

Examples in `examples/` have mostly been copied from [COMPAS OCC](https://github.com/compas-dev/compas_occ) which is used as benchmark for this project.

## Documentation

Full documentation: <https://gramaziokohler.github.io/compas_brep/>

- [What is a Brep?](https://gramaziokohler.github.io/compas_brep/brep-basics/) — the shape model, in one page
- [Architecture](https://gramaziokohler.github.io/compas_brep/architecture/) — what happens where
- [Examples](https://gramaziokohler.github.io/compas_brep/examples/) — runnable scripts by topic
- [Adding a new operation](https://gramaziokohler.github.io/compas_brep/contributing/) — extending compas_brep across both backends
- [API Reference](https://gramaziokohler.github.io/compas_brep/reference/compas_brep/)

## Installation

**Base (no backend):**

```bash
pip install compas_brep
```

**With [OCC backend](https://github.com/CadQuery/OCP):**

```bash
pip install "compas_brep[occ]"
```

Both the 7.x and 8.x series of `cadquery-ocp-novtk` are supported, and pip picks the
right one for your interpreter: 8.x requires Python >= 3.11, so Python 3.10 resolves
to the latest 7.9.x instead.

The Rhino backend is available automatically when running inside Rhino.

## Usage

```python
import os
from compas_brep import Brep, DATA
from compas_viewer import Viewer

brep = Brep.from_step(os.path.join(DATA, "box_with_holes.stp"))

for face in brep.faces:
    print(face.surface)  # Plane for flat faces, NurbsSurface for curved faces

viewer = Viewer()
viewer.scene.add(brep)

viewer.show()

```

## Running tests

Install the OCC backend and run:

```bash
uv pip install "cadquery-ocp-novtk>=7.8"
pytest -m occ -q
```

## COMPAS 3 development migration

The `compas3` branch prepares 0.5.0.dev0 for COMPAS 3. Core Brep construction
uses this package through metadata-discovered OCP plugins; install `compas_brep[occ]`
on Python 3.10+. New applications can keep `from compas.geometry import Brep`.
The existing external Brep API remains supported. Internal backend operations
have their own plugin domain. Core topology components preserve shared identity
and implement the core component interfaces.

Optional operations still require qualification; unsupported core controls raise
explicit errors. Use the sibling `compas_framework` development profiles for
editable source resolution and candidate wheel qualification.
