import MainHeader from '@/components/main-header';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'AI Analytics',
  description: 'Explore our range of AI analytics and their capabilities',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <>
      <div className='flex flex-col flex-grow overflow-hidden'>
        <MainHeader title={'Analytics'} />
        {children}
      </div>
    </>
  );
}
