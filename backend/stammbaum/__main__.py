"""Start: uv run python -m stammbaum"""

import sys

import uvicorn

from stammbaum.config import HOST, PORT, load_settings
from stammbaum.instance import ALREADY_RUNNING_MESSAGE, AlreadyRunning, single_instance
from stammbaum.main import create_app


def main() -> None:
    # Auch der Browserbetrieb zählt: Server und Programmfenster teilen sich die Datenbank.
    try:
        with single_instance(load_settings().data_dir):
            uvicorn.run(create_app(), host=HOST, port=PORT)
    except AlreadyRunning:
        sys.exit(ALREADY_RUNNING_MESSAGE)


if __name__ == "__main__":
    main()
