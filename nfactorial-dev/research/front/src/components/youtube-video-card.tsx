import { useState } from 'react';
import { Dialog, DialogTrigger, DialogContent } from '@/components/ui/dialog';
import { Loader2, Link2, Share } from 'lucide-react';
import { Video } from '@/types/video';
import YoutubeVideoDetails from './youtube-video-details';
import { toast } from '@/hooks/use-toast';

export const StatusBadge = ({
  status,
  errorMessage,
}: {
  status: string;
  errorMessage?: string;
}) => {
  const getStatusConfig = (status: string) => {
    const configs = {
      pending: { color: 'bg-yellow-500', text: 'In Queue' },
      downloading: { color: 'bg-blue-500', text: 'Downloading' },
      slicing: { color: 'bg-blue-500', text: 'Processing' },
      transcribing: { color: 'bg-blue-500', text: 'Transcribing' },
      nuggetsing: { color: 'bg-blue-500', text: 'Extracting' },
      packing: { color: 'bg-blue-500', text: 'Finishing' },
      done: { color: 'bg-green-500', text: 'Ready' },
      error: { color: 'bg-red-500', text: errorMessage || 'Failed' },
    };
    return configs[status as keyof typeof configs] || configs.pending;
  };

  const config = getStatusConfig(status);
  const isProcessing = !['done', 'error'].includes(status);

  return (
    <div className='flex items-center gap-2 px-2 py-1 rounded-full bg-background/80 backdrop-blur-sm border shadow-sm'>
      {isProcessing && <Loader2 className='h-3 w-3 animate-spin' />}
      <div className={`h-2 w-2 rounded-full ${config.color}`} />
      <span className='text-xs font-medium'>{config.text}</span>
    </div>
  );
};

export const ShareButtons = ({ video }: { video: Video }) => {
  const handleCopyLink = () => {
    const url = 'https://research.nfactorial.dev/youtube/' + video.id;
    navigator.clipboard.writeText(url);
    toast({
      title: 'Link copied to clipboard!',
      variant: 'default',
    });
  };

  const handleShareOnX = () => {
    const shareText = `💡 Check out valuable insights from "${video.title}"\n\nRead them here: https://research.nfactorial.dev/youtube/${video.id}\n\nNuggets were created by AI. Available on Product Hunt:\n`;
    const platformUrl = 'https://www.producthunt.com/posts/nfactorial-nuggets';
    const twitterIntentUrl = `https://x.com/intent/tweet?text=${encodeURIComponent(
      shareText
    )}&url=${encodeURIComponent(platformUrl)}`;
    window.open(twitterIntentUrl, '_blank', 'noopener,noreferrer');
  };

  return (
    <div className='flex gap-2 mt-2'>
      <button
        onClick={handleCopyLink}
        className='inline-flex items-center gap-1.5 text-xs text-gray-500 hover:text-gray-700 p-1.5 rounded-md hover:bg-gray-100 transition-all'
      >
        <Link2 className='w-3.5 h-3.5' />
        <span className='hidden sm:inline'>Copy link</span>
      </button>
      <button
        onClick={handleShareOnX}
        className='inline-flex items-center gap-1.5 text-xs text-gray-500 hover:text-gray-700 p-1.5 rounded-md hover:bg-gray-100 transition-all'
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
  );
};

const YoutubeVideoCard = ({ video }: { video: Video }) => {
  const [open, setOpen] = useState(false);
  const isProcessing = !['done', 'error'].includes(video.status);

  return (
    <Dialog
      open={open}
      onOpenChange={setOpen}
    >
      <DialogTrigger asChild>
        <div className='group relative overflow-hidden rounded-lg border border-border hover:border-foreground/20 cursor-pointer'>
          <div className='relative'>
            <div className='aspect-video overflow-hidden bg-muted'>
              <img
                src={video.thumbnail_url}
                alt={`Thumbnail of ${video.title}`}
                className='h-full w-full object-cover transition-transform duration-300 group-hover:scale-105'
              />
            </div>
            <div className='absolute top-2 right-2'>
              <StatusBadge
                status={video.status}
                errorMessage={video.status_message}
              />
            </div>
          </div>

          <div className='p-4'>
            <h3 className='line-clamp-2 text-base font-medium leading-tight mb-2'>
              {video.title}
            </h3>

            <div className='flex flex-col gap-1'>
              {!isProcessing && (
                <>
                  <span className='text-sm text-muted-foreground'>
                    {video.nuggets?.length || 0} nuggets extracted
                  </span>
                  <ShareButtons video={video} />
                </>
              )}
            </div>
          </div>
        </div>
      </DialogTrigger>

      {open && (
        <DialogContent
          className={`max-w-screen-md ${
            video.status === 'error' ? 'h-fit' : 'h-[90vh]'
          } overflow-y-auto`}
        >
          {video.status === 'error' ? (
            <div className='flex flex-col items-center justify-center space-y-4 p-8'>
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
                Processing Failed
              </p>
              {video.status_message && (
                <p className='text-sm text-red-600 text-center max-w-md'>
                  {video.status_message}
                </p>
              )}
              <p className='text-xs text-muted-foreground'>
                You can try processing this video again
              </p>
            </div>
          ) : isProcessing ? (
            <div className='flex flex-col items-center justify-center space-y-4 p-8'>
              <Loader2 className='h-8 w-8 animate-spin text-primary' />
              <p className='text-lg font-medium'>Processing your video...</p>
              <p className='text-sm text-muted-foreground'>
                We&apos;ll notify you when it&apos;s ready
              </p>
            </div>
          ) : (
            <YoutubeVideoDetails video={video} />
          )}
        </DialogContent>
      )}
    </Dialog>
  );
};

export default YoutubeVideoCard;
