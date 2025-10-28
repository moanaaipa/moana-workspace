import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial Research',
  description:
    'Talk to Hundreds of Files and Links with Ease: Upload your files and links to get instant answers, summaries, and insights.',
  keywords:
    'AI assistant, knowledge base, document analysis, research aid, information retrieval, personalized AI, file-based AI, RAG',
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
      <div className='flex flex-col flex-grow overflow-hidden bg-secondary'>
        {children}
      </div>
    </>
  );
}
