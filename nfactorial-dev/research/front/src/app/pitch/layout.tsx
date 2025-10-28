import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial Research - Pitch Deck Analyzer',
  description:
    'Generate comprehensive investment memos in 5 minutes with our AI-powered pitch deck analyzer. Get detailed pre-mortem assessments, team evaluations, and market analysis based on Y Combinator criteria. Perfect for investors and VCs analyzing early-stage startups from pre-seed to Series A.',
  keywords:
    'pitch deck analysis, investment memo generator, startup evaluation, pre-mortem assessment, team analysis, market analysis, YC criteria, startup metrics, TAM SAM SOM, venture capital tools, startup investment, pitch deck scoring',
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
