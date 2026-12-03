import console from 'node:console';
import process from 'node:process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import ts from 'typescript';

import { localTarget, location, sourceRoot } from './fsd-boundaries.js';

export function dependencyCycles(graph) {
  const visiting = new Set();
  const complete = new Set();
  const route = [];
  const cycles = [];

  function visit(file) {
    if (complete.has(file)) {
      return;
    }
    if (visiting.has(file)) {
      cycles.push([...route.slice(route.indexOf(file)), file]);
      return;
    }
    visiting.add(file);
    route.push(file);
    for (const target of graph.get(file) ?? []) {
      visit(target);
    }
    route.pop();
    visiting.delete(file);
    complete.add(file);
  }

  for (const file of graph.keys()) {
    visit(file);
  }
  return cycles;
}

function collectModules(directory, problems) {
  const modules = [];
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const candidate = path.join(directory, entry.name);
    if (entry.isDirectory()) {
      if (['.gitkeep', 'generated', 'assets'].includes(entry.name)) {
        continue;
      }
      const relative = path.relative(sourceRoot, candidate);
      if (fs.readdirSync(candidate).length === 0) {
        problems.push(relative + ' пустой каталог');
        continue;
      }
      modules.push(...collectModules(candidate, problems));
    } else if (/\.[cm]?[jt]sx?$/.test(entry.name)) {
      modules.push(candidate);
    }
  }
  return modules;
}

function readDependencies(file, allModules) {
  const tree = ts.createSourceFile(
    file,
    fs.readFileSync(file, 'utf8'),
    ts.ScriptTarget.Latest,
    true,
  );
  const deps = new Set();

  function record(node) {
    if (node && ts.isStringLiteralLike(node)) {
      const base = localTarget(file, node.text);
      if (base) {
        const match = [
          base,
          base + '.ts',
          base + '.tsx',
          base + '.js',
          path.join(base, 'index.ts'),
          path.join(base, 'index.tsx'),
        ].find((target) => allModules.has(target));
        if (match) {
          deps.add(match);
        }
      }
    }
  }

  function walk(node) {
    if (ts.isImportDeclaration(node) || ts.isExportDeclaration(node)) {
      record(node.moduleSpecifier);
    } else if (ts.isCallExpression(node) && node.expression.kind === ts.SyntaxKind.ImportKeyword) {
      record(node.arguments[0]);
    } else if (ts.isImportTypeNode(node) && ts.isLiteralTypeNode(node.argument)) {
      record(node.argument.literal);
    }
    ts.forEachChild(node, walk);
  }

  walk(tree);
  return deps;
}

export function checkProject() {
  const problems = [];
  const modules = new Set(collectModules(sourceRoot, problems));
  const slices = new Set();
  const graph = new Map();

  for (const file of modules) {
    const source = location(file);
    if (source?.sliced) {
      slices.add(path.join(sourceRoot, source.name, source.slice));
    }
    graph.set(file, readDependencies(file, modules));
  }
  for (const slice of slices) {
    if (!modules.has(path.join(slice, 'index.ts'))) {
      problems.push(path.relative(sourceRoot, slice) + ' требуется публичный index.ts');
    }
  }
  for (const cycle of dependencyCycles(graph)) {
    problems.push(
      'Цикл зависимостей ' + cycle.map((file) => path.relative(sourceRoot, file)).join(' → '),
    );
  }
  return problems;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const problems = checkProject();
  if (problems.length) {
    console.error(problems.join('\n'));
    process.exitCode = 1;
  }
}
