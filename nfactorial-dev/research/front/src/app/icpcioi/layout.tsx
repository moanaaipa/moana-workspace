import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial Research - IOI/ICPC Programmers Career Analysis',
  description:
    'Explore career trajectories of International Olympiad in Informatics (IOI) and International Collegiate Programming Contest (ICPC) finalists. Track migration patterns, top employers, and skill trends among competitive programming champions. Essential tool for tech recruiters and programming enthusiasts.',
  keywords:
    'competitive programming, IOI finalists, ICPC winners, tech careers, programmer migration, top tech employers, programming skills analysis, competitive programmer tracking, tech recruitment insights, programming career paths',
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
