import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'nFactorial Nuggets - Golden Nuggets from YouTube Podcasts',
  description:
    'Paste a YouTube link (podcast, lecture, interview), and we will produce the list of AI-curated “golden nuggets” from the video — surprising, thought-provoking, high insight density, anti-cliché quotes.',
  keywords:
    'YouTube transcripts, video insights, podcast highlights, lecture notes, content analysis, quote extraction, transcript cleanup, video summarization, educational tools, research assistant, content curation',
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
