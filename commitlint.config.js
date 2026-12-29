const RELEASE = /^chore: release v\d+\.\d+\.\d+$/;
const ENDS_WITH_ISSUE = /\(#\d+\)$/;
const DEPENDABOT = /^build\(deps/;

const isExempt = (header) => RELEASE.test(header) || DEPENDABOT.test(header);

export default {
  extends: ['@commitlint/config-conventional'],
  plugins: [
    {
      rules: {
        'ends-with-issue': ({ header }) => [
          isExempt(header) || ENDS_WITH_ISSUE.test(header),
          'end the first line with its issue, such as (#12)',
        ],
        'one-line': ({ header, body, footer }) => [
          isExempt(header) || (!body && !footer),
          'keep the commit to one line, with no trailers',
        ],
      },
    },
  ],
  rules: {
    'ends-with-issue': [2, 'always'],
    'one-line': [2, 'always'],
  },
};
