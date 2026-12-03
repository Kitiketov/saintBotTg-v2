from fastapi import Response


async def disable_caching(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
