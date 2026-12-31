import type { Metadata, Viewport } from 'next';
import { Geist, Geist_Mono, Manrope } from 'next/font/google';
import { Suspense } from 'react';

import { SITE_DESCRIPTION, SITE_NAME } from '@/shared/config/site';
import { THEME_BOOT_SCRIPT } from '@/shared/lib/theme';
import { Hints } from '@/shared/ui/overlay/Hints';
import { ThemeSync } from '@/shared/ui/theme/ThemeSync';
import { ErrorReports } from '@/widgets/error-reports';
import './tokens/index.css';
import './globals.css';

const manrope = Manrope({
  variable: '--font-sans',
  subsets: ['latin'],
  display: 'swap',
});

const geist = Geist({
  variable: '--font-ui',
  subsets: ['latin'],
  display: 'swap',
});

const geistMono = Geist_Mono({
  variable: '--font-mono',
  subsets: ['latin'],
  display: 'swap',
});

export const metadata: Metadata = {
  title: { default: SITE_NAME, template: `%s | ${SITE_NAME}` },
  description: SITE_DESCRIPTION,
  applicationName: SITE_NAME,
  robots: { index: false, follow: false },
};

export const viewport: Viewport = { colorScheme: 'light dark' };

export default function RootLayout({ children }: LayoutProps<'/'>) {
  return (
    <html
      lang="en"
      data-scroll-behavior="smooth"
      className={`${manrope.variable} ${geist.variable} ${geistMono.variable}`}
      data-theme="dark"
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_BOOT_SCRIPT }} />
      </head>
      <body>
        <ThemeSync />
        <Suspense>
          <ErrorReports />
        </Suspense>
        {children}
        <Hints />
      </body>
    </html>
  );
}
