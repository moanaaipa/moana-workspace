import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial AI - Calls Analyzer',
  description: 'Analyze thousands of call transcriptions in hours, not days',
  keywords: 'call analysis, sales call, support call, transcription analysis',
  authors: [
    {
      name: 'nFactorial AI, nfactorial.dev, Arman Suleimenov, Nurdaulet Bolatov, Alibek Seitov, Nurlan Kudaibergen, Alen Abeshov, Batyr Sardarbekov',
    },
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return <>{children}</>;
}
