import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Video } from '@/types/video';
import Link from 'next/link';

const YoutubeVideoDetails = ({ video }: { video: Video }) => {
  return (
    <Card
      key={video.id}
      className='border-none bg-slate-50'
    >
      <CardHeader>
        <CardTitle>
          <Link
            href={video.url}
            target='_blank'
          >
            <div className='flex flex-row items-center'>
              <img
                src={video.thumbnail_url}
                alt={`Thumbnail of ${video.title}`}
                className='h-16 mr-4'
              />
              <div className='text-base font-normal not-italic font-serif text-blue-500 hover:underline'>
                {video.title}
              </div>
            </div>
          </Link>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <CardDescription className='space-y-4'>
          {video.nuggets.map((nugget, idx) => (
            <blockquote
              key={nugget.id}
              className='text-xl italic font-semibold text-gray-900 dark:text-white'
            >
              {idx !== 0 && <hr className='mb-4 border-gray-200' />}
              <svg
                className='w-4 h-4 text-gray-400 dark:text-gray-600 mb-4'
                aria-hidden='true'
                xmlns='http://www.w3.org/2000/svg'
                fill='currentColor'
                viewBox='0 0 18 14'
              >
                <path d='M6 0H2a2 2 0 0 0-2 2v4a2 2 0 0 0 2 2h4v1a3 3 0 0 1-3 3H2a1 1 0 0 0 0 2h1a5.006 5.006 0 0 0 5-5V2a2 2 0 0 0-2-2Zm10 0h-4a2 2 0 0 0-2 2v4a2 2 0 0 0 2 2h4v1a3 3 0 0 1-3 3h-1a1 1 0 0 0 0 2h1a5.006 5.006 0 0 0 5-5V2a2 2 0 0 0-2-2Z' />
              </svg>
              <div className='group'>
                <p className='text-base text-black font-normal not-italic font-serif'>
                  {nugget.text.replace(/^["']|["']$/g, '')}
                  <div className='flex flex-wrap items-center gap-2 mt-2'>
                    <Link
                      target='_blank'
                      href={nugget.url}
                      className='text-blue-500 hover:underline inline-flex items-center'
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
        </CardDescription>
      </CardContent>
    </Card>
  );
};

export default YoutubeVideoDetails;
