import path from 'node:path';
import { URL, fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../src', import.meta.url));
const layers = ['shared', 'entities', 'features', 'widgets', 'pages', 'app'];

function location(file) {
  const parts = path.relative(root, file).split(path.sep);
  const layer = layers.indexOf(parts[0]);
  return layer < 0 ? undefined : { layer, slice: parts[1], rest: parts.slice(2) };
}

export const fsdBoundaries = {
  meta: { type: 'problem', schema: [], messages: {
    direction: 'Импорт между слайсами одного слоя или из вышестоящего слоя.',
    publicApi: 'Импортируй слайс через его публичный index.',
    unknown: 'Модуль src должен принадлежать одному из слоёв FSD.',
  } },
  create(context) {
    const source = location(context.filename);
    if (!source) return { Program: (node) => context.report({ node, messageId: 'unknown' }) };

    function check(node) {
      if (typeof node?.value !== 'string') return;
      const request = node.value;
      if (!request.startsWith('.') && !request.startsWith('/src/')) return;
      const target = location(request.startsWith('/src/')
        ? path.resolve(root, request.slice('/src/'.length))
        : path.resolve(path.dirname(context.filename), request));
      if (!target) {
        context.report({ node, messageId: 'unknown' });
        return;
      }
      const sliced = target.layer > 0 && target.layer < layers.length - 1;
      if (target.layer > source.layer || (sliced && target.layer === source.layer && target.slice !== source.slice)) {
        context.report({ node, messageId: 'direction' });
      } else if (sliced && target.layer !== source.layer && target.rest.length
        && !(target.rest.length === 1 && /^index(?:\.[cm]?[jt]sx?)?$/.test(target.rest[0]))) {
        context.report({ node, messageId: 'publicApi' });
      }
    }

    return {
      ImportDeclaration: ({ source }) => check(source),
      ExportNamedDeclaration: ({ source }) => check(source),
      ExportAllDeclaration: ({ source }) => check(source),
      ImportExpression: ({ source }) => check(source),
      TSImportType: ({ source, argument }) => check(source ?? argument?.literal),
    };
  },
};
