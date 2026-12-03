import assert from 'node:assert/strict';
import test from 'node:test';
import { URL, fileURLToPath } from 'node:url';
import { RuleTester } from 'eslint';
import tseslint from 'typescript-eslint';

import { fsdBoundaries } from './fsd-boundaries.js';
import { checkProject, dependencyCycles } from './fsd-structure.js';

const file = (name) => fileURLToPath(new URL('../src/' + name, import.meta.url));
const page = file('pages/room/ui/room-route/room-route.tsx');
const entityApi = file('entities/room/api/room.ts');
const featureApi = file('features/room-join/api/join-room.ts');

new RuleTester({ languageOptions: { parser: tseslint.parser } }).run(
  'fsd/boundaries',
  fsdBoundaries,
  {
    valid: [
      { filename: page, code: 'import "../room-screen/room-screen"' },
      { filename: page, code: 'import "/src/features/room-setup"' },
      { filename: page, code: 'import "/src/shared/assets/paper.png"' },
      { filename: page, code: 'import "/src/shared/ui/action-button"' },
      { filename: entityApi, code: 'import { api } from "/src/shared/api"; api.GET("/rooms");' },
      {
        filename: featureApi,
        code: 'import { api as client } from "/src/shared/api"; client.POST("/join");',
      },
      {
        filename: file('entities/room/model/types.ts'),
        code: 'import type { components } from "/src/shared/api"; export type Room = components["schemas"]["RoomDetail"];',
      },
    ],
    invalid: [
      { filename: page, code: 'import "/src/pages/join"', errors: [{ messageId: 'direction' }] },
      { filename: page, code: 'import "/src/app/router"', errors: [{ messageId: 'direction' }] },
      {
        filename: page,
        code: 'export * from "/src/entities/room/model/cache"',
        errors: [{ messageId: 'publicApi' }],
      },
      {
        filename: page,
        code: 'import("/src/features/room-setup/api/create-room")',
        errors: [{ messageId: 'publicApi' }],
      },
      {
        filename: page,
        code: 'import "/src/shared/ui/field/model/types"',
        errors: [{ messageId: 'publicApi' }],
      },
      { filename: page, code: 'import "/src/pages/room"', errors: [{ messageId: 'ownBarrel' }] },
      {
        filename: page,
        code: 'import { api as client } from "/src/shared/api"; client.GET("/rooms");',
        errors: [{ messageId: 'transport' }],
      },
      { filename: page, code: 'fetch("/rooms")', errors: [{ messageId: 'transport' }] },
      { filename: page, code: 'window["fetch"]("/rooms")', errors: [{ messageId: 'transport' }] },
      {
        filename: entityApi,
        code: 'import { api as client } from "/src/shared/api"; client["POST"]("/rooms");',
        errors: [{ messageId: 'write' }],
      },
      {
        filename: featureApi,
        code: 'import * as http from "/src/shared/api"; http.api.GET("/rooms");',
        errors: [{ messageId: 'read' }],
      },
      {
        filename: page,
        code: 'import type { components } from "/src/shared/api";',
        errors: [{ messageId: 'generated' }],
      },
      {
        filename: page,
        code: 'type RouteProps = { id: string };',
        errors: [{ messageId: 'model' }],
      },
      {
        filename: file('pages/room/index.ts'),
        code: 'export const route = () => null;',
        errors: [{ messageId: 'barrel' }],
      },
      {
        filename: file('pages/room/index.ts'),
        code: 'export { useJoinRoom } from "/src/features/room-join";',
        errors: [{ messageId: 'barrel' }],
      },
      {
        filename: file('features/room-join/join.ts'),
        code: 'export function join() {}',
        errors: [{ messageId: 'structure' }],
      },
      {
        filename: page,
        code: 'function RoomRoute() {} function GiftForm() {}',
        errors: [{ messageId: 'component' }],
      },
    ],
  },
);

test('allows an acyclic graph and returns the complete import cycle', () => {
  const graph = new Map([
    ['page', ['widget']],
    ['feature', ['entity']],
    ['widget', ['feature']],
    ['entity', []],
  ]);
  assert.deepEqual(dependencyCycles(graph), []);
  graph.set('entity', ['widget']);
  assert.deepEqual(dependencyCycles(graph), [['widget', 'feature', 'entity', 'widget']]);
});

test('checks the source tree and module graph', () => {
  assert.deepEqual(checkProject(), []);
});
