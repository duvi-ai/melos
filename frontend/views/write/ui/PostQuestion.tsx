'use client';

import { useState, type FormEvent } from 'react';

import { MOST_ANSWER_CHARACTERS } from '@/entities/post';
import { Button } from '@/shared/ui/action/Button';
import { Input } from '@/shared/ui/field/Input';
import styles from './write.module.css';

export function PostQuestion({
  question,
  isNeeded,
  pending,
  onAnswer,
}: {
  question: string;
  isNeeded: boolean;
  pending: boolean;
  onAnswer: (text: string) => void;
}) {
  const [text, setText] = useState('');
  const answer = text.trim();

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (answer && !pending) onAnswer(answer);
  }

  return (
    <form className={styles.asked} onSubmit={onSubmit}>
      <p className={styles.askedWhy} data-needed={isNeeded || undefined}>
        {isNeeded ? 'One question first' : 'One question to make it better'}
      </p>
      <p>{question}</p>
      <div className={styles.answer}>
        <Input
          aria-label={question}
          placeholder="One sentence is enough"
          maxLength={MOST_ANSWER_CHARACTERS}
          value={text}
          readOnly={pending}
          onChange={(event) => setText(event.target.value)}
        />
        <Button
          variant="primary"
          type="submit"
          pending={pending}
          disabled={!answer}
        >
          Answer
        </Button>
      </div>
    </form>
  );
}
