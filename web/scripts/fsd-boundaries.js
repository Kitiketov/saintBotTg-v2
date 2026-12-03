import path from 'node:path';
import { URL, fileURLToPath } from 'node:url';

export const sourceRoot = fileURLToPath(new URL('../src', import.meta.url));
const layers = ['shared', 'entities', 'features', 'widgets', 'pages', 'app'];
const segments = new Set(['api', 'model', 'ui', 'lib']);
const reads = new Set(['GET', 'HEAD', 'OPTIONS']);
const methods = new Set([...reads, 'POST', 'PUT', 'PATCH', 'DELETE', 'TRACE']);

export function location(file) {
  const [name, slice, ...rest] = path.relative(sourceRoot, file).split(path.sep);
  const layer = layers.indexOf(name);
  if (layer < 0) {
    return undefined;
  }
  return { name, layer, slice, rest, sliced: layer > 0 && layer < layers.length - 1 };
}

export function localTarget(file, request) {
  if (request.startsWith('/src/')) {
    return path.resolve(sourceRoot, request.slice('/src/'.length));
  }
  if (request.startsWith('.')) {
    return path.resolve(path.dirname(file), request);
  }
  return undefined;
}

function isIndex(name) {
  return /^index(?:\.[cm]?[jt]sx?)?$/.test(name);
}

function publicSlice(target) {
  return target.rest.length === 0 || (target.rest.length === 1 && isIndex(target.rest[0]));
}

function uiPublic(source, target) {
  if (target.name !== 'shared' || target.slice !== 'ui') {
    return true;
  }
  const [component, ...within] = target.rest;
  if (
    !component ||
    (source.name === 'shared' && source.slice === 'ui' && source.rest[0] === component)
  ) {
    return true;
  }
  if (isIndex(component)) {
    return true;
  }
  return within.length === 0 || (within.length === 1 && isIndex(within[0]));
}

function memberName(node) {
  return node?.computed ? node.property?.value : node?.property?.name;
}

function definesComponent(node) {
  const declaration = node.declaration ?? node;
  const isComponentName = (name) => typeof name === 'string' && /^[A-Z]/.test(name);
  if (declaration.type === 'FunctionDeclaration') {
    return isComponentName(declaration.id?.name) ? 1 : 0;
  }
  if (declaration.type !== 'VariableDeclaration') {
    return 0;
  }
  return declaration.declarations.filter(
    ({ id, init }) =>
      isComponentName(id.name) &&
      ['ArrowFunctionExpression', 'FunctionExpression', 'CallExpression'].includes(init?.type),
  ).length;
}

export const fsdBoundaries = {
  meta: {
    type: 'problem',
    schema: [],
    messages: {
      direction: 'Импорт между слайсами одного слоя или из вышестоящего слоя.',
      publicApi: 'Импортируй модуль через его публичный index.',
      ownBarrel: 'Импорт внутри слайса должен указывать на исходный модуль.',
      unknown: 'Модуль src должен принадлежать одному из слоёв FSD.',
      structure: 'Помести файл в api, model, ui или lib соответствующего слайса.',
      barrel: 'index.ts содержит только явные реэкспорты собственного публичного API.',
      model: 'Именованные типы и интерфейсы объявляй в model.',
      component: 'Храни один React-компонент в TSX-файле в его собственной папке.',
      transport: 'HTTP-клиент доступен только в api предметных сущностей и features.',
      read: 'Запросы на чтение принадлежат entities/{entity}/api.',
      write: 'Мутации принадлежат features/{feature}/api.',
      generated: 'Типы предметных сущностей бери из их model.',
    },
  },
  create(context) {
    const source = location(context.filename);
    if (!source) {
      return { Program: (node) => context.report({ node, messageId: 'unknown' }) };
    }

    const file = path.basename(context.filename);
    const isBarrel = isIndex(file);
    const inSharedApi = source.name === 'shared' && source.slice === 'api';
    const inModel = source.rest.slice(0, -1).includes('model');
    const inApi = source.rest[0] === 'api' && ['entities', 'features'].includes(source.name);
    const clients = new Set(['api']);
    const namespaces = new Set();
    function report(node, messageId) {
      context.report({ node, messageId });
    }

    function check(node) {
      if (typeof node?.value !== 'string') {
        return undefined;
      }
      const resolved = localTarget(context.filename, node.value);
      if (!resolved) {
        return undefined;
      }
      const target = location(resolved);
      if (!target) {
        report(node, 'unknown');
        return undefined;
      }
      if (
        target.layer > source.layer ||
        (target.sliced && target.layer === source.layer && target.slice !== source.slice)
      ) {
        report(node, 'direction');
      } else if (
        (target.sliced && target.layer !== source.layer && !publicSlice(target)) ||
        !uiPublic(source, target)
      ) {
        report(node, 'publicApi');
      } else if (
        target.sliced &&
        target.layer === source.layer &&
        target.slice === source.slice &&
        publicSlice(target)
      ) {
        report(node, 'ownBarrel');
      }
      return target;
    }

    function importDeclaration(node) {
      const target = check(node.source);
      if (node.source.value === 'openapi-fetch' && !inSharedApi) {
        report(node, 'transport');
      }
      if (target?.name !== 'shared' || target.slice !== 'api' || inSharedApi) {
        return;
      }
      if (!publicSlice(target)) {
        report(node.source, 'publicApi');
      }
      for (const specifier of node.specifiers) {
        if (specifier.type === 'ImportNamespaceSpecifier' || specifier.imported?.name === 'api') {
          if (!inApi) {
            report(specifier, 'transport');
          }
          if (specifier.type === 'ImportNamespaceSpecifier') {
            namespaces.add(specifier.local.name);
          } else {
            clients.add(specifier.local.name);
          }
        }
        if (specifier.imported?.name === 'components' && !(source.name === 'entities' && inModel)) {
          report(specifier, 'generated');
        }
      }
    }

    function callExpression(node) {
      const { callee } = node;
      if (
        !inSharedApi &&
        (callee.name === 'fetch' ||
          (memberName(callee) === 'fetch' &&
            ['window', 'globalThis', 'self'].includes(callee.object?.name)))
      ) {
        report(node, 'transport');
      }
      if (callee.type !== 'MemberExpression') {
        return;
      }
      const method = memberName(callee);
      if (!methods.has(method)) {
        return;
      }
      const receiver = callee.object;
      if (
        !clients.has(receiver.name) &&
        !(memberName(receiver) === 'api' && namespaces.has(receiver.object?.name))
      ) {
        return;
      }
      if (!inApi) {
        if (receiver.name === 'api') {
          report(node, 'transport');
        }
      } else if (reads.has(method) && source.name !== 'entities') {
        report(node, 'read');
      } else if (!reads.has(method) && source.name !== 'features') {
        report(node, 'write');
      }
    }

    return {
      Program(node) {
        if (
          source.sliced &&
          !(isBarrel && source.rest.length === 1) &&
          !segments.has(source.rest[0])
        ) {
          report(node, 'structure');
        }
        if (
          isBarrel &&
          node.body.some(
            (entry) =>
              entry.type !== 'ExportNamedDeclaration' ||
              !entry.source ||
              entry.specifiers.length === 0,
          )
        ) {
          report(node, 'barrel');
        }
        if (file.endsWith('.tsx')) {
          const count = node.body.reduce((total, entry) => total + definesComponent(entry), 0);
          const directory = path.basename(path.dirname(context.filename));
          if (
            count > 1 ||
            (count > 0 &&
              (directory !== file.slice(0, -4) ||
                (source.slice !== 'ui' && source.rest[0] !== 'ui')))
          ) {
            report(node, 'component');
          }
        }
      },
      ImportDeclaration: importDeclaration,
      ExportNamedDeclaration(node) {
        const target = check(node.source);
        if (
          isBarrel &&
          source.sliced &&
          target &&
          (target.layer !== source.layer || target.slice !== source.slice)
        ) {
          report(node, 'barrel');
        }
      },
      ExportAllDeclaration: ({ source: target }) => check(target),
      ImportExpression: ({ source: target }) => check(target),
      TSImportType: ({ source: target, argument }) => check(target ?? argument?.literal),
      TSTypeAliasDeclaration(node) {
        if (!inModel) {
          report(node, 'model');
        }
      },
      TSInterfaceDeclaration(node) {
        if (!inModel) {
          report(node, 'model');
        }
      },
      CallExpression: callExpression,
    };
  },
};
