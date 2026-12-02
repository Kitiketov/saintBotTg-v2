# Web / Mini App

- React, TypeScript, Vite, CSS Modules, TanStack Query, React Router и Playwright. FSD: app → pages → widgets → features → entities → shared. Межсрезовые импорты через public API.
- Единственный визуальный источник — [арт-версия Figma](https://www.figma.com/design/QJgtbN3aAuh2WPtjTAb95Y/Untitled?node-id=97-6752). См. [правила переноса](../docs/frontend-design.md), [roadmap](../docs/frontend-roadmap.md) и [progress](../docs/frontend-progress.md).
- До реализации получай структуру и эталон через Figma MCP. Храни оригинальные SVG/PNG локально, переноси Auto Layout через Flexbox/Grid. Не редактируй Figma.
- Сначала UI-каталог и визуальная приёмка главной, затем остальные экраны. Контрактные моки и каталог доступны только для dev/test.
- Telegram SDK изолирован в `shared/platform`; initData и личные данные не логируются. Вход и публикация обычного сайта вне релиза.
- Генерируй типы из OpenAPI, доступность действий бери из capabilities, обрабатывай loading/error/empty/success. Не меняй `backend/`, `bot/` и `contracts/`.
