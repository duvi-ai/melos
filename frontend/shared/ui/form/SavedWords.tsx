'use client';

import { useId } from 'react';

import { useAutosave } from '@/shared/lib/use-autosave';
import { WordsInput } from '../field/WordsInput';
import { SavedField } from './SavedField';

const MOST_WORDS = 100;
const LONGEST_WORD = 60;

function findProblem(words: string[]): string | null {
  if (words.length > MOST_WORDS)
    return `${MOST_WORDS} words is the most. Remove some first.`;
  const long = words.find((word) => word.length > LONGEST_WORD);
  return long
    ? `"${long.slice(0, 20)}…" is longer than ${LONGEST_WORD} characters. Remove it or make it shorter.`
    : null;
}

export function SavedWords({
  label,
  description,
  value,
  save,
}: {
  label: string;
  description?: string;
  value: string[];
  save: (words: string[]) => Promise<unknown>;
}) {
  const id = useId();
  const {
    value: words,
    error,
    saves,
    finish,
  } = useAutosave(value, save, findProblem);

  return (
    <SavedField
      stacked
      id={id}
      label={label}
      description={description}
      saves={saves}
      error={error}
    >
      <WordsInput
        id={id}
        words={words}
        placeholder="Type a word and press Enter"
        errorId={error ? `${id}-error` : undefined}
        onChange={finish}
      />
    </SavedField>
  );
}
