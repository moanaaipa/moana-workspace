import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial Research - Budget Analyzer',
  description:
    'Transform your annual financial data into actionable insights with our Budget Analyzer. Get detailed monthly breakdowns, smart spending recommendations, and automated transaction monitoring. Perfect for individuals and businesses looking to optimize their financial management.',
  keywords:
    'budget analysis, financial planning, expense tracking, income analysis, spending habits, financial optimization, transaction monitoring, bank statement analysis, personal finance, business budgeting, financial management tools',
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
