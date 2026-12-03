# Web / Mini App

- React, TypeScript, Vite, CSS Modules, TanStack Query, React Router и Playwright. FSD: app → pages → widgets → features → entities → shared. Межсрезовые импорты через public API.
- Единственный визуальный источник — [арт-версия Figma](https://www.figma.com/design/QJgtbN3aAuh2WPtjTAb95Y/Untitled?node-id=97-6752). См. [правила переноса](../docs/frontend-design.md), [roadmap](../docs/frontend-roadmap.md) и [progress](../docs/frontend-progress.md).
- До реализации получай структуру и эталон через Figma MCP. Храни оригинальные SVG/PNG локально, переноси Auto Layout через Flexbox/Grid. Не редактируй Figma.
- Сначала UI-каталог и визуальная приёмка главной, затем остальные экраны. Контрактные моки и каталог доступны только для dev/test.
- Telegram SDK изолирован в `shared/platform`; initData и личные данные не логируются. Вход и публикация обычного сайта вне релиза.
- Генерируй типы из OpenAPI, доступность действий бери из capabilities, обрабатывай loading/error/empty/success. Не меняй `backend/`, `bot/` и `contracts/`.

## Структура фронтенда

- Слайсы `pages`, `widgets`, `features` и `entities` используют сегменты `api`, `model`, `ui` и `lib` по мере необходимости. `index.ts` содержит только явные реэкспорты собственного публичного API. Внутри слайса импортируй исходный модуль.
- Запросы чтения размещай в `entities/<entity>/api`, мутации в `features/<feature>/api`. HTTP-клиент, обработка ответов и инфраструктура сессий находятся в `shared/api`. Сценарий входа через Telegram находится в `features/telegram-auth`.
- Ключи и опции TanStack Query, хуки запросов и мутаций, валидацию и именованные типы размещай в `model`. Модели предметной области ссылаются на сгенерированный OpenAPI. Страницы связывают навигацию и сценарии, widgets собирают крупные части экрана.
- Размещай по одному компоненту в TSX-файле внутри папки компонента. CSS Module храни рядом. Стили объединяй, когда их действительно используют несколько компонентов. Общие токены и шрифты находятся в `shared/styles`.
- У каждого компонента `shared/ui` свой публичный `index.ts`. Галерея `/dev/ui.html` использует те же компоненты.
- Используй фигурные скобки в управляющих конструкциях. Перед коммитом запускай `pnpm format:check`, `pnpm lint`, `pnpm typecheck` и проверки затронутых сценариев. Линтер проверяет границы, публичный API, структуру и расположение запросов. Проверка графа отслеживает циклы статических, ленивых и типовых импортов.
