import { defineConfig, globalIgnores } from 'eslint/config';
import nextVitals from 'eslint-config-next/core-web-vitals';
import nextTs from 'eslint-config-next/typescript';

const intoSlice = {
  regex: '^@/(features|widgets|views)/[^/]+/(?!(server|client)$)',
  message: 'Import a slice through its index.ts, server.ts, or client.ts.',
};

const intoEntity = {
  regex: '^@/entities/[^/]+/(?!(server|client)$)',
  message: 'Import an entity through its index.ts, server.ts, or client.ts.',
};

const siblingEntity = {
  regex: '^@/entities/(?![^/]+/@x/)',
  message: 'An entity reaches a sibling entity only through its @x file.',
};

function above(...layers) {
  return {
    regex: `^@/(${layers.join('|')})(/|$)`,
    message: `This layer may not import from ${layers.join(', ')}. See frontend/AGENTS.md.`,
  };
}

function restrict(files, ...patterns) {
  return {
    files,
    rules: { 'no-restricted-imports': ['error', { patterns }] },
  };
}

const noComments = {
  meta: { type: 'suggestion', schema: [] },
  create: (context) => ({
    Program() {
      for (const comment of context.sourceCode.getAllComments()) {
        if (/^\s*eslint-disable/.test(comment.value)) continue;
        context.report({
          loc: comment.loc,
          message: 'Names explain the code, docs explain why. No comments.',
        });
      }
    },
  }),
};

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    plugins: { melos: { rules: { 'no-comments': noComments } } },
    rules: { 'melos/no-comments': 'error' },
  },
  restrict(['app/**', 'proxy.ts'], intoSlice, intoEntity),
  restrict(['views/**'], above('views'), intoSlice, intoEntity),
  restrict(['widgets/**'], above('views', 'widgets'), intoSlice, intoEntity),
  restrict(['features/**'], above('views', 'widgets', 'features'), intoEntity),
  restrict(
    ['entities/**'],
    above('views', 'widgets', 'features'),
    siblingEntity,
  ),
  restrict(['shared/**'], above('views', 'widgets', 'features', 'entities')),
  globalIgnores(['.next/**', 'out/**', 'build/**', 'next-env.d.ts']),
]);

export default eslintConfig;
