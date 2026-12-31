import { useEffect } from 'react';

type Report = (error: Error) => void;

const waiting: Error[] = [];
let report: Report = (error) => waiting.push(error);

export function sendReportsWith(send: Report): void {
  report = send;
  waiting.splice(0).forEach(send);
}

export function useReportError(error: Error & { digest?: string }): void {
  useEffect(() => {
    if (!error.digest) report(error);
  }, [error]);
}
