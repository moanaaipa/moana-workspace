import MainHeader from '@/components/main-header';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Discover our AI agents',
  description: 'Explore our range of AI agents and their capabilities',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <>
      <div className='flex flex-col flex-grow overflow-hidden'>
        <MainHeader title={'Introduce Akio to your database'} />
        {children}
      </div>
    </>
  );
}
