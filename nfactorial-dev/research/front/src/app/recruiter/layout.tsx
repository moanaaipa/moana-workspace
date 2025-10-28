import MainHeader from '@/components/main-header';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'AI Recruitment agent',
  description:
    'Search for the best software engineer or data specialist in 15,000+ developers from Kazakhstan',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return <>{children}</>;
}
