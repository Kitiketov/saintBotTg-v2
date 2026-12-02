from collections.abc import Awaitable, Callable
from typing import cast

from fastapi import Request
from punq import Container


class AppContainer(Container):
    def share[T](self, service: type[T], instance: T) -> None:
        self.register(service, instance=instance)

    def get[T](self, service: type[T]) -> T:
        return self.resolve(service)


def inject[T](service: type[T]) -> Callable[[Request], Awaitable[T]]:
    async def dependency(request: Request) -> T:
        container = cast(AppContainer, request.app.state.container)
        return container.get(service)

    return dependency
