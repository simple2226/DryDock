"""`python -m drydock_api.migrations`: create every index on the database in `MONGO_URL`."""

from __future__ import annotations

import asyncio
import os

from drydock_api.db import create_client, get_database
from drydock_api.migrations.indexes import migrate


async def _main() -> None:
    client = create_client(os.environ.get("MONGO_URL", "mongodb://localhost:27017/drydock"))
    try:
        names = await migrate(get_database(client))
        print(f"migrations: {len(names)} indexes ensured")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(_main())
