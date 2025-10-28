import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial AI - Kaspi Analyst',
  description: 'Analyze thousands of transactions in hours, not days',
  keywords: 'revenue analysis, transaction analysis',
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
