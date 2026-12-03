import { readFile, writeFile } from 'node:fs/promises';

import { expect } from '@playwright/test';
import type { Page, TestInfo } from '@playwright/test';
import pixelmatch from 'pixelmatch';
import { PNG } from 'pngjs';

export async function waitForArtwork(page: Page) {
  await page.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all(Array.from(document.images, (image) => image.decode()));
  });
}

type IconRegion = { label: string; x: number; y: number; size: number };
type Region = { x: number; y: number; width: number; height: number };

export async function compareWithFigma(
  page: Page,
  testInfo: TestInfo,
  file: string,
  tolerance: number,
  { icons = [], region }: { icons?: IconRegion[]; region?: Region } = {},
) {
  await waitForArtwork(page);

  const actualImage = await page.screenshot({ scale: 'css', clip: region });
  const reference = PNG.sync.read(await readFile(new URL(`./reference/${file}`, import.meta.url)));
  const expected = region ? new PNG({ width: region.width, height: region.height }) : reference;
  if (region) {
    PNG.bitblt(reference, expected, region.x, region.y, region.width, region.height, 0, 0);
  }
  const actual = PNG.sync.read(actualImage);
  expect([actual.width, actual.height]).toEqual([expected.width, expected.height]);

  const { width, height } = expected;
  const diff = new PNG({ width, height });
  const overlay = new PNG({ width, height });
  for (let i = 0; i < overlay.data.length; i++) {
    overlay.data[i] = Math.round(((actual.data[i] ?? 0) + (expected.data[i] ?? 0)) / 2);
  }

  const count = pixelmatch(expected.data, actual.data, diff.data, width, height, {
    threshold: 0.1,
  });
  await Promise.all([
    writeFile(testInfo.outputPath('browser.png'), actualImage),
    writeFile(testInfo.outputPath('overlay.png'), PNG.sync.write(overlay)),
    writeFile(testInfo.outputPath('diff.png'), PNG.sync.write(diff)),
  ]);

  expect(
    count / (width * height),
    `${count} pixels differ from the original Figma render`,
  ).toBeLessThanOrEqual(tolerance);

  for (const { label, x, y, size } of icons) {
    const expectedIcon = new PNG({ width: size, height: size });
    const actualIcon = new PNG({ width: size, height: size });
    PNG.bitblt(expected, expectedIcon, x, y, size, size, 0, 0);
    PNG.bitblt(actual, actualIcon, x, y, size, size, 0, 0);
    const iconDiff = pixelmatch(expectedIcon.data, actualIcon.data, null, size, size, {
      threshold: 0.1,
    });
    expect(
      iconDiff / (size * size),
      `${label}: ${iconDiff} pixels differ from Figma`,
    ).toBeLessThanOrEqual(0.045);
  }
}
