import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial Research - Top VC Funds Database',
  description:
    'Access a comprehensive database of 3000+ startups from leading venture capital portfolios. Filter by year, industry, or funding amount for real-time insights into VC trends. Perfect for researchers, investors, and data analysts seeking venture capital intelligence.',
  keywords:
    'venture capital database, VC portfolios, startup funding, investment data, funding analytics, startup research, industry trends, real-time filters, funding amounts, VC analysis, startup database',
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
