import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial Research - S&P 500 Analysis ',
  description:
    'The S&P500 2024 Results agent performs financial analysis on S&P 500 companies, supporting pair comparisons, histograms, and profitability insights. A powerful tool for financial analysts and decision-makers needing quick, actionable insights.',
  keywords:
    'S&P500 analysis, financial data, company comparisons, histograms, pivot tables, profitability insights, Q1 2024 results, Q2 2024 results, Q3 2024 results, Q4 2024 results, financial analytics, stock market analysis, company performance metrics',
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
