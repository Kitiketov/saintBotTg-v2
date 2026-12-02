# Web / Mini App

- React + TypeScript + Vite, CSS Modules, TanStack Query, FSD: app → pages → widgets → features → entities → shared; межсрезовые импорты через public API.
- Используй [чистовой Figma](https://www.figma.com/design/QJgtbN3aAuh2WPtjTAb95Y/Untitled?node-id=74-3192) и [правила переноса](../docs/frontend-design.md).
- Figma MCP: оригинальные ассеты, компоненты, variants, токены и Auto Layout; основная вёрстка Flexbox/Grid, без самовольного редизайна.
- Сначала библиотека и один экран, затем остальные; сравнивай скриншоты Playwright с Figma на 360/390/426 px и проверяй safe areas.
- Telegram SDK только в `shared/platform`; страницы независимы от платформы; публичный вход не реализовывать.
- Используй OpenAPI и generated types; capabilities определяют действия, backend повторно проверяет права.
- Пока API недоступен, контрактные моки только в dev/test; не выдумывай поля и не меняй `backend/`, `bot/`, `contracts/`.
- Обрабатывай loading/error/empty; не логируй initData и личные данные.
