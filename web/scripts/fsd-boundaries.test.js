import { URL, fileURLToPath } from 'node:url';
import { RuleTester } from 'eslint';

import { fsdBoundaries } from './fsd-boundaries.js';

const page = fileURLToPath(new URL('../src/pages/room/route.tsx', import.meta.url));

new RuleTester().run('fsd/boundaries', fsdBoundaries, {
  valid: [
    { filename: page, code: 'import "./screen"' },
    { filename: page, code: 'import "../../features/room-setup"' },
    { filename: page, code: 'import "../../shared/assets/paper.png"' },
  ],
  invalid: [
    { filename: page, code: 'import "../join"', errors: [{ messageId: 'direction' }] },
    { filename: page, code: 'import "/src/app/router"', errors: [{ messageId: 'direction' }] },
    { filename: page, code: 'export * from "../../entities/room/internal"', errors: [{ messageId: 'publicApi' }] },
    { filename: page, code: 'import("../../features/room-setup/rules")', errors: [{ messageId: 'publicApi' }] },
  ],
});
