"""Measure joins and room reads inside an isolated Compose test project."""

import argparse
import asyncio
import math
import os
from collections import defaultdict
from secrets import randbelow
from time import perf_counter
from typing import Any

from aiohttp import ClientSession, ClientTimeout


async def run(users: int, concurrency: int, reads: int) -> None:
    service = os.environ["SANTA_BOT_SERVICE_TOKEN"]
    durations: dict[str, list[float]] = defaultdict(list)
    limit = asyncio.Semaphore(concurrency)
    async with ClientSession(
        "http://api:8000", timeout=ClientTimeout(total=30)
    ) as client:

        async def request(
            name: str,
            method: str,
            path: str,
            token: str,
            status: int,
            body: dict[str, Any] | None = None,
        ) -> Any:
            started = perf_counter()
            async with client.request(
                method, path, headers={"Authorization": f"Bearer {token}"}, json=body
            ) as response:
                if response.status != status:
                    raise RuntimeError(
                        f"{name}: expected HTTP {status}, got {response.status}"
                    )
                result = await response.json()
            durations[name].append(perf_counter() - started)
            return result

        async def session() -> str:
            result = await request(
                "auth",
                "POST",
                "/internal/v1/auth/telegram",
                service,
                200,
                {
                    "telegram_user_id": str(randbelow(2**51) + 2**51),
                    "display_name": "Load fixture",
                },
            )
            return str(result["access_token"])

        owner = await session()
        room = await request(
            "create",
            "POST",
            "/api/v1/rooms",
            owner,
            201,
            {
                "name": "Load fixture",
                "participates": True,
                "settings": {
                    "budget_min": None,
                    "budget_max": None,
                    "currency": "RUB",
                    "exchange_date": None,
                    "exchange_type": "secret",
                },
            },
        )
        room_path = f"/api/v1/rooms/{room['id']}"
        invitation = await request(
            "invitation", "GET", f"{room_path}/invitation", owner, 200
        )

        async def authorize() -> str:
            async with limit:
                return await session()

        tokens = await asyncio.gather(*(authorize() for _ in range(users)))
        started = perf_counter()

        async def join_and_read(token: str) -> None:
            async with limit:
                await request(
                    "join",
                    "POST",
                    "/api/v1/rooms/join",
                    token,
                    200,
                    {"code": invitation["code"]},
                )
                for _ in range(reads):
                    await request("read", "GET", room_path, token, 200)

        async with asyncio.TaskGroup() as group:
            for token in tokens:
                group.create_task(join_and_read(token))

        elapsed = perf_counter() - started
        final = await request("verify", "GET", room_path, owner, 200)
        if final["stats"]["participants"] != users + 1:
            raise RuntimeError("Unexpected participant count after concurrent joins")

    for kind in ("join", "read"):
        samples = sorted(durations[kind])
        p95 = samples[math.ceil(0.95 * len(samples)) - 1]
        print(f"{kind}: {len(samples)} requests, p95 {p95 * 1000:.1f} ms")
    print(f"{users * (reads + 1) / elapsed:.1f} requests/s, no unexpected responses")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--users", type=int, default=50)
    parser.add_argument("--concurrency", type=int, default=25)
    parser.add_argument("--reads", type=int, default=5)
    args = parser.parse_args()
    if not (1 <= args.concurrency <= args.users and args.reads >= 1):
        parser.error("require 1 <= concurrency <= users and reads >= 1")
    asyncio.run(run(args.users, args.concurrency, args.reads))


if __name__ == "__main__":
    main()
