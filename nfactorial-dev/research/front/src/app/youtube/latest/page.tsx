'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import Header from '@/components/main-header';
import UploadReportForm from '@/components/ui/pitch-deck-upload';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import {
  LeftSidebarTrigger,
  useLeftSidebar,
} from '@/components/ui/left-sidebar';
import { Dialog, DialogContent, DialogTrigger } from '@/components/ui/dialog';
import Link from 'next/link';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from '@/components/ui/card';
import { Loader2 } from 'lucide-react';

interface Video {
  id: string;
  url: string;
  title: string;
  thumbnail_url: string;
  eta: string;
  nuggets: {
    id: string;
    text: string;
    reason: string;
    url: string;
    created_at: string;
    updated_at: string;
  }[];
  status: string;
  created_at: string;
  updated_at: string;
}

const VideoCard = (props: { video: Video }) => {
  const video = props.video;
  const [open, setOpen] = useState(false);
  const leftSidebar = useLeftSidebar();
  return (
    <Dialog
      open={open}
      onOpenChange={setOpen}
    >
      <DialogTrigger asChild>
        {/* class="items-center justify-center gap-2 whitespace-nowrap rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0 border border-input bg-background hover:bg-accent hover:text-accent-foreground h-10 px-4 py-2 w-full flex flex-row" */}
        <div className='flex flex-col gap-2 hover:bg-accent cursor-pointer rounded-md transition-colors justify-center p-4'>
          <img
            src={video.thumbnail_url}
            alt={`Thumbnail of ${video.title}`}
            className='w-full'
          />
          <div className='text-base font-normal not-italic font-serif text-blue-500 text-left'>
            {video.title}
          </div>
          <div className='text-base font-normal not-italic font-serif text-muted-foreground text-left'>
            {video.nuggets.length + ' nuggets'}
          </div>
        </div>
      </DialogTrigger>
      <DialogContent className='max-w-screen-md h-[90%] overflow-y-auto p-8'>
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
                  <p className='text-base text-black font-normal not-italic font-serif'>
                    {nugget.text.replace(/^["']|["']$/g, '')}{' '}
                    <Link
                      target='_blank'
                      href={nugget.url}
                      className='text-blue-500 hover:underline'
                    >
                      Jump to video
                    </Link>
                  </p>
                </blockquote>
              ))}
            </CardDescription>
          </CardContent>
        </Card>
      </DialogContent>
    </Dialog>
  );
};

const YoutubePage = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [videos, setVideos] = useState<Video[]>([]);
  const leftSidebar = useLeftSidebar();

  const listVideos = async () => {
    try {
      setIsLoading(true);
      const response = await backendApiInstance.get('/api/mctube', {
        params: { page: 1, page_size: 500 },
      });
      const videos_list: Video[] = response.data;
      setVideos(videos_list);
      setIsLoading(false);
    } catch (error: any) {
      setIsLoading(false);
      console.error('Error fetching videos:', error.message);
      toast({
        title: 'Error',
        description: 'Please try again later',
        variant: 'destructive',
      });
    }
  };

  useEffect(() => {
    listVideos();
  }, []);

  return (
    <div className='min-h-screen flex flex-col flex-grow overflow-hidden'>
      <header className='relative flex items-center h-16 border-b border-border'>
        <div className='absolute left-4'>
          <LeftSidebarTrigger
            location='header'
            onClick={leftSidebar.toggleSidebar}
            className='w-10 h-10'
          />
        </div>
        <div className='flex-1 flex flex-col items-center justify-center'>
          <h1 className='text-base sm:text-lg md:text-xl font-bold'>
            Latest Golden Nuggets
          </h1>
          <Link
            href='/youtube'
            className='text-blue-500 hover:underline'
          >
            Go to Home
          </Link>
        </div>
      </header>
      <main
        className={
          'flex flex-grow flex-col items-center overflow-auto bg-background h-[90vh] p-4 w-full'
        }
      >
        {isLoading && (
          <div className='flex w-full justify-center'>
            <Loader2 className='h-10 w-10 animate-spin text-blue-500' />
          </div>
        )}
        <div className='container grid grid-cols-4 gap-4'>
          {videos.map((video) => (
            <VideoCard
              key={video.id}
              video={video}
            />
          ))}
        </div>
      </main>
    </div>
  );
};

export default YoutubePage;
