import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';

const DASHES = /[\u2013\u2014]/;
const BINARY = /\.(blend|gif|ico|png|jpg|webp|woff2)$/;
const VERBATIM = new Set(['LICENSE', 'CODE_OF_CONDUCT.md']);

const files = execFileSync(
  'git',
  ['ls-files', '--cached', '--others', '--exclude-standard', '-z'],
  { encoding: 'utf8' },
)
  .split('\0')
  .filter((file) => file && existsSync(file))
  .filter((file) => !BINARY.test(file) && !VERBATIM.has(file));

const problems = files.flatMap((file) =>
  readFileSync(file, 'utf8')
    .split('\n')
    .flatMap((line, index) =>
      DASHES.test(line) ? [`${file}:${index + 1} has a long dash`] : [],
    ),
);

if (problems.length > 0) {
  console.error(problems.join('\n'));
  process.exit(1);
}
console.log(`Text: ${files.length} files, all pass.`);
