'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { Dialog, DialogContent, DialogTrigger } from '@/components/ui/dialog';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Loader2 } from 'lucide-react';
import Link from 'next/link';
import {
  LeftSidebarTrigger,
  useLeftSidebar,
} from '@/components/ui/left-sidebar';
import MarkdownRenderer from '@/components/markdown-renderer';
import { Button } from '@/components/ui/button';

interface LectureVideo {
  id: string;
  url: string;
  title: string;
  markdown: string | null;
  created_at: string;
  updated_at: string;
}

const VideoCard = (props: {
  video: LectureVideo;
  updateMarkdown: (id: string, newMarkdown: string) => void;
}) => {
  const { video, updateMarkdown } = props;
  const [open, setOpen] = useState(false);
  const [isDownloading, setIsDownloading] = useState(false);
  const { getToken } = useAuth();
  const [isUpdating, setIsUpdating] = useState(false);

  const handleUpdateVideo = async () => {
    try {
      setIsUpdating(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const updatePayload = {
        title: video.title, // Replace with the new title if needed
        markdown: video.markdown, // Replace with the new markdown if needed
      };

      const response = await backendApiInstance.post(
        `/api/zarina/${video.id}`,
        updatePayload,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      toast({
        title: 'Update Successful',
        description: `Video "${response.data.title}" has been updated successfully.`,
        variant: 'default',
      });

      // Update local state if necessary
      updateMarkdown(video.id, response.data.markdown);
    } catch (error: any) {
      console.error('Error updating video:', error.message);
      toast({
        title: 'Update Failed',
        description: 'Unable to update the video. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsUpdating(false);
    }
  };

  const handleDownload = async () => {
    try {
      setIsDownloading(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.get(`/api/zarina/${video.id}`, {
        headers: { Authorization: `Bearer ${token}` },
        responseType: 'blob',
      });

      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${video.title}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      toast({
        title: 'Download Failed',
        description: 'Unable to download the PDF. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={setOpen}
    >
      <DialogTrigger asChild>
        <div className='flex flex-col gap-2 hover:bg-accent/50 cursor-pointer rounded-lg transition-colors justify-center p-4 border border-border/50 bg-card'>
          <div className='aspect-video bg-muted/20 flex items-center justify-center rounded-md'>
            <div className='text-4xl'>📝</div>
          </div>
          <div className='text-base font-normal not-italic font-serif text-primary text-left line-clamp-2'>
            {video.title}
          </div>
          <div className='text-sm font-normal not-italic font-serif text-muted-foreground text-left'>
            {new Date(video.created_at).toLocaleDateString()}
          </div>
        </div>
      </DialogTrigger>
      <DialogContent className='max-w-screen-md h-[90%] overflow-y-auto p-8 bg-background border-border/50'>
        <Card className='border-border/50 bg-card'>
          <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
            <CardTitle className='text-lg font-normal not-italic font-serif'>
              <Link
                href={video.url}
                target='_blank'
                className='text-primary hover:text-primary/80 transition-colors'
              >
                {video.title}
              </Link>
            </CardTitle>
            {video.markdown && (
              <>
                <Button
                  size='sm'
                  onClick={handleUpdateVideo}
                  disabled={isUpdating}
                  className='ml-2'
                >
                  {isUpdating ? (
                    <>
                      <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                      Updating...
                    </>
                  ) : (
                    'Update Markdown'
                  )}
                </Button>
                <Button
                  size='sm'
                  onClick={handleDownload}
                  disabled={isDownloading}
                  className='ml-2'
                >
                  {isDownloading ? (
                    <>
                      <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                      Downloading...
                    </>
                  ) : (
                    <>
                      <span className='mr-2'>⬇️</span>
                      PDF
                    </>
                  )}
                </Button>
              </>
            )}
          </CardHeader>
          <CardContent>
            {video.markdown !== null ? (
              <div className='prose prose-invert max-w-none'>
                <textarea
                  className='w-full resize-none overflow-hidden'
                  value={video.markdown || ''}
                  onChange={(e) => {
                    updateMarkdown(video.id, e.target.value);
                  }}
                  ref={(textarea) => {
                    if (textarea) {
                      textarea.style.height = 'auto'; // Reset height initially
                      textarea.style.height = `${textarea.scrollHeight}px`; // Set to content height
                    }
                  }}
                />
              </div>
            ) : (
              <div className='text-center text-muted-foreground py-8'>
                <Loader2 className='h-8 w-8 animate-spin mx-auto mb-4 text-primary' />
                <p>Analysis in progress...</p>
              </div>
            )}
          </CardContent>
        </Card>
      </DialogContent>
    </Dialog>
  );
};

const LectureLatestPage = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [videos, setVideos] = useState<LectureVideo[]>([]);
  const leftSidebar = useLeftSidebar();
  const { getToken } = useAuth();

  const updateMarkdown = (id: string, newMarkdown: string) => {
    setVideos((prevVideos) =>
      prevVideos.map((video) =>
        video.id === id ? { ...video, markdown: newMarkdown } : video
      )
    );
  };

  const listVideos = async () => {
    try {
      setIsLoading(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.get('/api/zarina', {
        headers: { Authorization: `Bearer ${token}` },
      });

      // Sort videos by creation date, newest first
      const sortedVideos = response.data.sort(
        (a: LectureVideo, b: LectureVideo) =>
          new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
      );

      setVideos(sortedVideos);
    } catch (error: any) {
      console.error('Error fetching videos:', error.message);
      toast({
        title: 'Error',
        description: 'Please try again later',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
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
            Latest Video Analyses
          </h1>
          <Link
            href='/lecture'
            className='text-blue-500 hover:underline'
          >
            New Analysis
          </Link>
        </div>
      </header>
      <main className='flex flex-grow flex-col items-center overflow-auto bg-background h-[90vh] p-4 w-full'>
        {isLoading && (
          <div className='flex w-full justify-center'>
            <Loader2 className='h-10 w-10 animate-spin text-blue-500' />
          </div>
        )}
        <div className='container grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4'>
          {videos.map((video) => (
            <VideoCard
              key={video.id}
              video={video}
              updateMarkdown={updateMarkdown}
            />
          ))}
        </div>
        {!isLoading && videos.length === 0 && (
          <div className='text-center text-muted-foreground mt-8'>
            No videos analyzed yet
          </div>
        )}
      </main>
    </div>
  );
};

export default LectureLatestPage;
