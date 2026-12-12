# Build and release

## Documentation

Run the combined preview from the repository root.

```bash
uv run --no-project --python 3.13 --with-requirements requirements-docs.txt python scripts/build_docs.py --open
```

The command opens the bilingual site at [localhost:8000](http://127.0.0.1:8000/)
and prints its address. Select **Русский** in the header to open the corresponding
page under `/ru/`. Restart the preview to rebuild after editing the sources.

With the dependencies from `requirements-docs.txt` installed, run
`python scripts/build_docs.py` to build both editions into `site/` and
check their links. Use `--serve` to start the preview and open the printed
address yourself. Pass `--port 0` to choose a free port automatically.

English pages live in `docs/`. Russian pages live in `docs/ru/`. Keep file
names aligned across editions so the language link can open the same page.
Both editions use the templates in `overrides/` and the stylesheet at
`docs/stylesheets/chsu.css`.

The API reference uses mkdocstrings. The English docstrings live in the
Python source. Their Russian translations are in `scripts/docstrings.ru.toml`,
keyed by fully qualified Python name. Update the translation when you edit
a docstring that appears in the API reference. Keep the parameter names and
Google-style section names such as `Args`, `Returns`, `Raises`, and `Attributes`.

The red used for headings and primary controls comes from the university's
published palette. The logo file is the one used by the university's learning
portal. [CHSU brand book, 2015](https://www.chsu.ru/upload/documents/universitet/simvolika/%D0%A7%D0%93%D0%A3%20%28Brandbook%29_06.2015.pdf#page=6) · [CHSU learning portal](https://sdo.chsu.ru/)

`.readthedocs.yaml` publishes both editions as one site. Connect the
repository in the Read the Docs dashboard. After the first build, add the
public URL to `project.urls.Documentation` and the README.
[Deploying Zensical on Read the Docs](https://docs.readthedocs.com/platform/latest/intro/zensical.html)

## Local checks

Install the package, documentation dependencies, and checkers in the same
Python environment. Run these commands from the repository root.

```bash
python -m pip install -e . -r requirements-docs.txt mypy ruff
ruff check .
ruff format --check .
mypy --strict .
```

## Python package

The version lives in `chsu_schedule/__meta__.py`. Before releasing, update
`CHANGELOG.md` and check both distributions.

```bash
python -m pip install build twine
python -m build
python -m twine check --strict dist/*
```

For the first PyPI release, create a Pending Trusted Publisher with these settings.

| Setting | Value |
| --- | --- |
| PyPI project name | `chsu_schedule` |
| Owner | `vovchic17` |
| Repository name | `chsu_schedule` |
| Workflow name | `deploy.yml` |
| Environment name | `pypi` |

Create the `pypi` environment in GitHub if needed. The workflow authenticates
to PyPI with OpenID Connect.
[Configure a PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/adding-a-publisher/)

The release tag must match the package version. For version `0.0.1`, commit
and push the release changes, then run these commands.

```bash
git tag v0.0.1
git push origin v0.0.1
```

GitHub Actions checks the version, builds and uploads both distributions
to PyPI, then creates a draft GitHub Release.
