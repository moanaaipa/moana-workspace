import MainHeader from '@/components/main-header';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'HR agent',
  description: 'ИИ-поиск по 15,000+ ИТ-специалистам из Казахстана',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <>
      <div className='flex flex-col flex-grow overflow-hidden'>
        <MainHeader title={''} />
        {children}
      </div>
    </>
  );
}
