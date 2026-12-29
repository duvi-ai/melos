import { spawn } from 'node:child_process';

const CHECKS = {
  text: ['node', ['scripts/check-text.mjs']],
  prettier: ['npx', ['--no-install', 'prettier', '--check', '.']],
  spelling: [
    'npx',
    ['--no-install', 'cspell', '--no-progress', '--gitignore', '.'],
  ],
  'backend lint': ['uv', ['run', 'ruff', 'check', '.'], 'backend'],
  'backend format': [
    'uv',
    ['run', 'ruff', 'format', '--check', '.'],
    'backend',
  ],
  'backend types': ['uv', ['run', 'pyright'], 'backend'],
  'backend structure': [
    'uv',
    ['run', 'python', 'scripts/check_structure.py'],
    'backend',
  ],
  'frontend lint': ['npm', ['run', '-s', 'lint'], 'frontend'],
  'frontend types': ['npm', ['run', '-s', 'typecheck'], 'frontend'],
  'frontend tokens': ['npm', ['run', '-s', 'check:tokens'], 'frontend'],
};

function run([command, args, cwd = '.']) {
  return new Promise((resolve) => {
    let output = '';
    const child = spawn(command, args, { cwd });
    const collect = (chunk) => (output += chunk);
    child.stdout.on('data', collect);
    child.stderr.on('data', collect);
    child.on('error', (error) => resolve({ ok: false, output: error.message }));
    child.on('close', (code) => resolve({ ok: code === 0, output }));
  });
}

const results = await Promise.all(
  Object.entries(CHECKS).map(async ([name, check]) => ({
    name,
    ...(await run(check)),
  })),
);

for (const { name, ok, output } of results) {
  console.log(`${ok ? 'pass' : 'FAIL'}  ${name}`);
  if (!ok) console.log(`\n${output.trim()}\n`);
}

process.exit(results.every(({ ok }) => ok) ? 0 : 1);
