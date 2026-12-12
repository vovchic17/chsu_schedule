import argparse
import subprocess
import sys
import webbrowser
from contextlib import suppress
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from importlib.util import find_spec
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / ".docs-build"


def publish(staged: Path) -> None:
    """Replace the existing static site after both editions have built."""
    destination = ROOT / "site"
    if destination.resolve() != destination:
        msg = (
            f"Site output must be a directory in the repository: {destination}"
        )
        raise ValueError(msg)
    if destination.exists() and not destination.is_dir():
        raise NotADirectoryError(destination)

    previous = staged.with_name("previous")
    if not staged.resolve().is_relative_to(BUILD_DIR):
        msg = f"Site staging must stay in the build directory: {staged}"
        raise ValueError(msg)
    if destination.exists():
        destination.rename(previous)
    try:
        staged.rename(destination)
    except OSError:
        if previous.exists():
            previous.rename(destination)
        raise


def preview(site: Path, port: int, *, open_browser: bool) -> None:
    """Serve the assembled site from its own directory on loopback."""
    handler = partial(SimpleHTTPRequestHandler, directory=site)
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Preview: {url}", flush=True)  # noqa: T201
        if open_browser:
            webbrowser.open(url)
        with suppress(KeyboardInterrupt):
            server.serve_forever()


def main() -> None:
    """Build the combined site or serve it on the loopback interface."""
    parser = argparse.ArgumentParser(
        description=(
            "Build both documentation languages and optionally "
            "serve a local preview."
        ),
    )
    parser.add_argument(
        "--serve", action="store_true", help="Preview the site"
    )
    parser.add_argument(
        "--open",
        dest="open_browser",
        action="store_true",
        help="Preview the site and open it in the default browser",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Preview port (default: 8000, use 0 for a free port)",
    )
    args = parser.parse_args()

    if find_spec("zensical") is None:
        parser.exit(1, "Install the dependencies in requirements-docs.txt.\n")
    if BUILD_DIR.resolve() != BUILD_DIR:
        msg = f"Docs builds must stay in the repository: {BUILD_DIR}"
        raise ValueError(msg)

    for config in ("zensical.toml", "zensical.ru.toml"):
        subprocess.run(  # noqa: S603
            [
                sys.executable,
                "-m",
                "zensical",
                "build",
                "--strict",
                "--config-file",
                config,
            ],
            cwd=ROOT,
            check=True,
        )

    with TemporaryDirectory(prefix="site-", dir=BUILD_DIR) as directory:
        staged = Path(directory) / "site"
        copytree(BUILD_DIR / "en", staged)
        copytree(BUILD_DIR / "ru", staged / "ru")

        if args.serve or args.open_browser:
            preview(staged, args.port, open_browser=args.open_browser)
        else:
            publish(staged)


if __name__ == "__main__":
    main()
