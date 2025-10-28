import MainHeader from '@/components/main-header';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial Research - Pricing Plans',
  description:
    'Choose the perfect plan for your research needs. From quick document analysis to deep AI-powered insights, our flexible pricing options suit both individuals and companies.',
  keywords:
    'AI research assistant, document analysis, LLAMA, GPT, quick search, deep search, PDF analysis, text analysis, link extraction, enterprise AI solutions, research pricing plans',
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
  return (
    <>
      <div className='flex flex-col flex-grow overflow-hidden'>
        <MainHeader />
        {children}
      </div>
    </>
  );
}
