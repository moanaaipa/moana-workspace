'use client';

import { useParams } from 'next/navigation';
import { useEffect, useState } from 'react';
import { Video } from '@/types/video';
import Link from 'next/link';
import { Loader2 } from 'lucide-react';
import backendApiInstance from '@/services';
import Header from '@/components/main-header';
import YoutubeVideoCard, {
  ShareButtons,
  StatusBadge,
} from '@/components/youtube-video-card';

export default function VideoPage() {
  const params = useParams();
  const [video, setVideo] = useState<Video | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchVideo = async () => {
      try {
        const videoId = Array.isArray(params.id) ? params.id[0] : params.id;
        const response = await backendApiInstance.get(
          `/api/mctube/video/${videoId}`
        );
        setVideo(response.data);
      } catch (err: any) {
        console.error('Error fetching video:', err);
        setError(err.response?.data?.detail || 'Failed to load video');
      } finally {
        setLoading(false);
      }
    };

    fetchVideo();
  }, [params.id]);

  if (loading) {
    return (
      <div className='min-h-screen flex items-center justify-center bg-background'>
        <div className='flex flex-col items-center gap-4'>
          <Loader2 className='h-8 w-8 animate-spin text-primary' />
          <p className='text-lg font-medium'>Loading video...</p>
        </div>
      </div>
    );
  }

  if (error || !video) {
    return (
      <div className='min-h-screen flex items-center justify-center bg-background'>
        <div className='flex flex-col items-center gap-4 text-center'>
          <div className='h-12 w-12 rounded-full bg-red-100 flex items-center justify-center'>
            <svg
              className='h-6 w-6 text-red-600'
              fill='none'
              viewBox='0 0 24 24'
              stroke='currentColor'
            >
              <path
                strokeLinecap='round'
                strokeLinejoin='round'
                strokeWidth={2}
                d='M6 18L18 6M6 6l12 12'
              />
            </svg>
          </div>
          <p className='text-lg font-medium text-red-900'>
            {error || 'Video not found'}
          </p>
          <Link
            href='/youtube'
            className='text-sm text-blue-500 hover:underline'
          >
            Back to videos
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className='min-h-screen bg-background flex-grow'>
      <Header title='nFactorial Nuggets' />
      <div className='container max-w-4xl mx-auto py-8 px-4'>
        <div className='bg-white dark:bg-white rounded-lg shadow-lg'>
          <div className='p-6 border-b border-gray-100'>
            <Link
              href={video.url}
              target='_blank'
              className='hover:opacity-80 transition-opacity'
            >
              <div className='flex flex-col sm:flex-row items-start sm:items-center gap-4'>
                <img
                  src={video.thumbnail_url}
                  alt={`Thumbnail of ${video.title}`}
                  className='h-24 sm:h-16 rounded-lg'
                />
                <div className='space-y-2 flex-grow'>
                  <div className='text-lg font-medium text-gray-900'>
                    {video.title}
                  </div>
                  <div className='flex items-center gap-4'>
                    <StatusBadge
                      status={video.status}
                      errorMessage={video.status_message}
                    />
                    <ShareButtons video={video} />
                  </div>
                </div>
              </div>
            </Link>
          </div>
          <div className='p-6'>
            <div className='space-y-6'>
              {video.nuggets.map((nugget, idx) => (
                <blockquote
                  key={nugget.id}
                  className='text-xl italic font-semibold text-gray-900'
                >
                  {idx !== 0 && <hr className='mb-6 border-gray-100' />}
                  <svg
                    className='w-4 h-4 text-gray-400 mb-4'
                    aria-hidden='true'
                    xmlns='http://www.w3.org/2000/svg'
                    fill='currentColor'
                    viewBox='0 0 18 14'
                  >
                    <path d='M6 0H2a2 2 0 0 0-2 2v4a2 2 0 0 0 2 2h4v1a3 3 0 0 1-3 3H2a1 1 0 0 0 0 2h1a5.006 5.006 0 0 0 5-5V2a2 2 0 0 0-2-2Zm10 0h-4a2 2 0 0 0-2 2v4a2 2 0 0 0 2 2h4v1a3 3 0 0 1-3 3h-1a1 1 0 0 0 0 2h1a5.006 5.006 0 0 0 5-5V2a2 2 0 0 0-2-2Z' />
                  </svg>
                  <div className='group'>
                    <p className='text-base text-gray-900 font-normal not-italic font-serif'>
                      {nugget.text.replace(/^["']|["']$/g, '')}
                      <div className='flex flex-wrap items-center gap-2 mt-2'>
                        <Link
                          target='_blank'
                          href={nugget.url}
                          className='text-blue-500 hover:underline text-sm'
                        >
                          Jump to video
                        </Link>
                        <button
                          onClick={() => {
                            const shareText = `${nugget.text.replace(
                              /^["']|["']$/g,
                              ''
                            )}\n\n🎥 via ${
                              video.title
                            }\n\nRead more insights here: https://research.nfactorial.dev/youtube/${
                              video.id
                            }\n\nNuggets were created by AI. Available on Product Hunt:\n`;
                            const platformUrl =
                              'https://www.producthunt.com/posts/nfactorial-nuggets';
                            const twitterIntentUrl = `https://x.com/intent/tweet?text=${encodeURIComponent(
                              shareText
                            )}&url=${encodeURIComponent(platformUrl)}`;
                            window.open(
                              twitterIntentUrl,
                              '_blank',
                              'noopener,noreferrer'
                            );
                          }}
                          className='inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground p-1.5 rounded-md hover:bg-accent transition-all'
                        >
                          <svg
                            viewBox='0 0 24 24'
                            className='w-3.5 h-3.5'
                          >
                            <path
                              fill='currentColor'
                              d='M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z'
                            />
                          </svg>
                          <span className='hidden sm:inline'>Share</span>
                        </button>
                      </div>
                    </p>
                  </div>
                </blockquote>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
