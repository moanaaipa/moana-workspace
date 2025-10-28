'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Loader2, History } from 'lucide-react';
import { Input } from '@/components/ui/input';
import MarkdownRenderer from '@/components/markdown-renderer';
import MainHeader from '@/components/main-header';
import { useRouter } from 'next/navigation';
import StripeSubscribeButton from '@/components/stripe-subscription-button';

interface LectureComponentProps {
  videoId?: string;
}

const LECTURE_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1QmCYCGMELJF59fVx8BGjrpP'
    : 'price_1QjeDOGMELJF59fVJ10mhSjl';

export const LectureComponent = ({ videoId }: LectureComponentProps) => {
  const router = useRouter();
  const [url, setUrl] = useState('');
  const [title, setTitle] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [shouldPoll, setShouldPoll] = useState(false);
  const [currentVideoId, setCurrentVideoId] = useState<string | null>(
    videoId || null
  );

  const [videoData, setVideoData] = useState<any>(null);
  const { getToken } = useAuth();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsProcessing(true);
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.post(
        '/api/zarina',
        {
          url,
          title,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      setCurrentVideoId(response.data.Lecture_video_id);
      setShouldPoll(true);
      toast({
        title: 'Processing Started',
        description: 'Your video is being analyzed...',
      });
    } catch (error: any) {
      console.error('Error starting video processing:', error);
      setIsProcessing(false);
      if (error.response?.status === 402) {
        const errorData = error.response.data.detail;

        toast({
          title: 'Payment Required',
          description: (
            <div className='space-y-2'>
              <p>{errorData}</p>
              <StripeSubscribeButton
                priceId={LECTURE_PRICE_ID}
                className='mt-2 w-full'
              >
                Upgrade to Continue ($19.99/month)
              </StripeSubscribeButton>
            </div>
          ),
          variant: 'destructive',
          duration: 10000,
        });
      } else {
        toast({
          title: 'Error',
          description: 'Failed to start video processing. Please try again.',
          variant: 'destructive',
        });
      }
    }
  };

  const handleViewLatest = () => {
    router.push('/lecture/latest');
  };

  const checkVideoStatus = async () => {
    if (!currentVideoId) {
      console.log('No video ID available');
      return;
    }

    try {
      console.log('Fetching token...');
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) {
        console.log('No token available');
        throw new Error('Authentication token is required.');
      }

      const response = await backendApiInstance.get('/api/zarina', {
        headers: { Authorization: `Bearer ${token}` },
      });

      const currentVideo = response.data.find(
        (video: any) => video.id === currentVideoId
      );

      if (currentVideo) {
        setVideoData(currentVideo);
        if (currentVideo.markdown) {
          setShouldPoll(false);
          setIsProcessing(false);
          if (!videoId) {
            toast({
              title: 'Analysis Complete',
              description: 'Your video analysis is ready!',
            });
          }
        }
      }
    } catch (error) {
      console.error('Error checking video status:', error);
      setShouldPoll(false);
    }
  };

  const handleDownload = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.get(
        `/api/zarina/${currentVideoId}`,
        {
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob',
        }
      );

      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${videoData?.title || title}.pdf`;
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
    }
  };

  useEffect(() => {
    const initialFetch = async () => {
      if (videoId) {
        setIsProcessing(true);
        await checkVideoStatus();
      }
    };

    initialFetch();
  }, [videoId, getToken]);

  useEffect(() => {
    if (!shouldPoll || !currentVideoId) return;

    const intervalId = setInterval(checkVideoStatus, 5000);
    return () => clearInterval(intervalId);
  }, [shouldPoll, currentVideoId]);

  if (videoId && !videoData && isProcessing) {
    return (
      <div className='flex items-center justify-center p-8'>
        <Loader2 className='h-8 w-8 animate-spin' />
      </div>
    );
  }

  return (
    <div className='flex items-center justify-center flex-grow'>
      <Card className='w-full max-w-4xl'>
        <CardContent className='space-y-4 pt-6'>
          {!videoId && !videoData && (
            <>
              <div className='flex justify-end mb-4'>
                <Button
                  onClick={handleViewLatest}
                  variant='outline'
                  className='flex items-center gap-2'
                >
                  <History className='h-4 w-4' />
                  View Latest Notes
                </Button>
              </div>
              <form
                onSubmit={handleSubmit}
                className='space-y-4'
              >
                <Input
                  type='text'
                  placeholder='Video URL'
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  disabled={isProcessing}
                  required
                />
                <Input
                  type='text'
                  placeholder='Title'
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  disabled={isProcessing}
                  required
                />
                <Button
                  type='submit'
                  className='w-full'
                  disabled={isProcessing || !url || !title}
                >
                  {isProcessing ? (
                    <>
                      <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                      Processing Video...
                    </>
                  ) : (
                    'Analyze Video'
                  )}
                </Button>
              </form>
            </>
          )}

          {videoData && (
            <div className='space-y-4'>
              <div className='flex justify-between items-center'>
                <h1 className='text-2xl font-bold'>{videoData.title}</h1>
                <Button
                  onClick={handleDownload}
                  disabled={!videoData.markdown}
                >
                  Download PDF
                </Button>
              </div>

              <div className='border-t pt-4'>
                {videoData.markdown ? (
                  <div className='max-w-none'>
                    <MarkdownRenderer content={videoData.markdown} />
                  </div>
                ) : (
                  <div className='text-center text-muted-foreground py-8'>
                    <Loader2 className='h-8 w-8 animate-spin mx-auto mb-4' />
                    <p>Analysis in progress...</p>
                  </div>
                )}
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default function LecturePage() {
  return (
    <div className='flex flex-col flex-grow overflow-hidden'>
      <MainHeader title={'Lecture agent'} />
      <LectureComponent />
    </div>
  );
}
