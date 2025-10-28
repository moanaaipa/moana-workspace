import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { ThemeProvider } from 'next-themes';
import { Toaster } from '@/components/ui/toaster';
import { ClerkProvider } from '@clerk/nextjs';
import { dark } from '@clerk/themes';
import { LeftSidebarProvider } from '@/components/ui/left-sidebar';
import { AppSidebar } from '@/components/sidebar/app-sidebar';
import { headers } from 'next/headers';
import { CSPostHogProvider } from '@/components/posthog-provider';
import { Provider as RollbarProvider } from '@rollbar/react';
import { clientConfig } from '@/rollbar';
import { RightSidebarProvider } from '@/components/ui/right-sidebar';
import QueryProvider from '@/components/query-provider';

const inter = Inter({ subsets: ['latin'] });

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
  const headersList = headers();
  const header_url = headersList.get('x-url') || '';
  const pathname = header_url.split('?')[0];
  const isAuth = pathname.includes('/sign-in') || pathname.includes('/sign-up');
  return (
    <RollbarProvider config={clientConfig}>
      <html
        lang='en'
        suppressHydrationWarning
      >
        <ClerkProvider
          appearance={{
            baseTheme: dark,
          }}
        >
          <head>
            <link
              rel='apple-touch-icon'
              sizes='180x180'
              href='/apple-touch-icon.png'
            />
            <link
              rel='icon'
              type='image/png'
              sizes='32x32'
              href='/favicon-32x32.png'
            />
            <link
              rel='icon'
              type='image/png'
              sizes='16x16'
              href='/favicon-16x16.png'
            />
            <link
              rel='manifest'
              href='/site.webmanifest'
            />
            <link
              rel='mask-icon'
              href='/safari-pinned-tab.svg'
              color='#5bbad5'
            />
            <meta
              name='msapplication-TileColor'
              content='#da532c'
            />
            <meta
              name='theme-color'
              content='#101113'
            />
          </head>
          <CSPostHogProvider>
            <body className={`${inter.className} flex flex-col h-screen`}>
              <ThemeProvider
                attribute='class'
                defaultTheme='dark'
                forcedTheme='dark'
                disableTransitionOnChange
              >
                {isAuth ? (
                  <>{children}</>
                ) : (
                  <QueryProvider>
                    <LeftSidebarProvider>
                      <RightSidebarProvider>
                        <div className='flex flex-grow overflow-hidden h-full'>
                          <AppSidebar />
                          {children}
                          {/* Main content */}
                        </div>
                      </RightSidebarProvider>
                    </LeftSidebarProvider>
                  </QueryProvider>
                )}
              </ThemeProvider>
              <Toaster />
            </body>
          </CSPostHogProvider>
        </ClerkProvider>
      </html>
    </RollbarProvider>
  );
}
