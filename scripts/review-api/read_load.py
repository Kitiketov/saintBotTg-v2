"""Reproduce the read profile on an API backed by seed.sql."""

import argparse
import asyncio
import hashlib
import math
import time
from collections import defaultdict
from uuid import UUID

from aiohttp import ClientSession, ClientTimeout, TCPConnector


def room_id(index):
    return str(
        UUID(hashlib.md5(f"room:{index}".encode(), usedforsecurity=False).hexdigest())
    )


def case(index, mode):
    subject = 1 + ((index * 17) % 10000)
    normal = f"/api/v1/rooms/{room_id((subject - 1) % 100)}"
    large = f"/api/v1/rooms/{room_id(200)}"
    if mode == "excluded":
        return "foreign", large, 404, max(subject, 1001)
    return (
        ("detail", normal, 200, subject),
        ("members", f"{normal}/members", 200, subject),
        ("wishlist", f"{normal}/wishlist/me", 200, subject),
        ("history", "/api/v1/rooms?scope=history", 200, subject),
    )[index % 4]


async def measure(url, concurrency, count, mode):
    samples = defaultdict(list)
    errors = defaultdict(int)
    queue = iter(range(count))
    async with ClientSession(
        url, connector=TCPConnector(limit=concurrency), timeout=ClientTimeout(total=30)
    ) as client:
        async with client.get(
            "/api/v1/users/me", headers={"Authorization": f"Bearer test:{1:038}"}
        ) as response:
            if (
                response.status != 200
                or (await response.json()).get("display_name") != "Fixture 1"
            ):
                raise RuntimeError("The benchmark fixture is required")
        for index in range(10):
            _, path, status, subject = case(index, mode)
            async with client.get(
                path, headers={"Authorization": f"Bearer test:{subject:038}"}
            ) as response:
                await response.read()
                if response.status != status:
                    raise RuntimeError(
                        f"Benchmark warmup returned HTTP {response.status}"
                    )

        async def worker():
            for index in queue:
                kind, path, status, subject = case(index, mode)
                start = time.perf_counter()
                try:
                    async with client.get(
                        path, headers={"Authorization": f"Bearer test:{subject:038}"}
                    ) as response:
                        await response.read()
                        if response.status != status:
                            errors[response.status] += 1
                except TimeoutError:
                    errors["timeout"] += 1
                samples[kind].append(1000 * (time.perf_counter() - start))

        started = time.perf_counter()
        await asyncio.gather(*(worker() for _ in range(concurrency)))
        rps = count / (time.perf_counter() - started)
    p95 = {
        kind: round(sorted(values)[math.ceil(len(values) * 0.95) - 1], 1)
        for kind, values in sorted(samples.items())
    }
    print(
        mode,
        "concurrency",
        concurrency,
        "count",
        count,
        "rps",
        round(rps, 1),
        "p95_ms",
        p95,
        "errors",
        dict(errors),
        flush=True,
    )
    if errors:
        raise RuntimeError("Unexpected benchmark responses")


async def main(url):
    for concurrency in (10, 50, 500):
        await measure(url, concurrency, 1600, "reads")
    await measure(url, 20, 600, "excluded")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Base URL of the isolated benchmark API")
    asyncio.run(main(parser.parse_args().url))
