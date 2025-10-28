import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial Research - Y Combinator Companies Database',
  description:
    'Explore comprehensive data on 5000+ Y Combinator graduate companies. Analyze trends by country, city, founder demographics, and alumni connections. Perfect for entrepreneurs and startup enthusiasts seeking insights into the YC ecosystem.',
  keywords:
    'Y Combinator database, YC startups, founder demographics, startup analysis, YC alumni, startup ecosystem, university analytics, startup trends, company history, YC graduates, startup research',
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
