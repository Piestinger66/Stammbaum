"""Start: uv run python -m stammbaum"""

import uvicorn

from stammbaum.config import HOST, PORT
from stammbaum.main import create_app


def main() -> None:
    uvicorn.run(create_app(), host=HOST, port=PORT)


if __name__ == "__main__":
    main()
