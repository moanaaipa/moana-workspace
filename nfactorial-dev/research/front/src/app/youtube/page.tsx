'use client';

import React, { useEffect, useState } from 'react';
import { useAuth } from '@clerk/nextjs';
import Header from '@/components/main-header';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Loader2, Check, Clock, BookOpen } from 'lucide-react';
import StripeSubscribeButton from '@/components/stripe-subscription-button';
import YoutubeVideoCard from '@/components/youtube-video-card';
import { Video } from '@/types/video';
import Link from 'next/link';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import {
  showLimitReachedToast,
  showTrialExpiredToast,
  showWelcomeToast,
} from '@/components/payment-toasts';
import agent from '@/agents/arthur/agent';

const YOUTUBE_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1Qh944GMELJF59fVGS7BA7qn'
    : 'price_1QgkVqGMELJF59fVl2HbbAkx';

const YoutubePage = () => {
  const [youtubeVideoId, setYoutubeVideoId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [currentLink, setCurrentLink] = useState('');
  const [recentVideos, setRecentVideos] = useState<Video[]>([]);
  const [showPromoDialog, setShowPromoDialog] = useState(false);
  const [promoCode, setPromoCode] = useState('');
  const [isApplyingPromo, setIsApplyingPromo] = useState(false);

  const { getToken } = useAuth();

  const applyPromoCode = async () => {
    try {
      setIsApplyingPromo(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.post(
        '/api/mctube/promo',
        { code: promoCode },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      if (response.data.status === 'ok') {
        toast({
          title: '🎉 Trial Activated!',
          description: (
            <div className='space-y-2'>
              <p className='font-medium text-primary'>
                Welcome to nFactorial Nuggets!
              </p>
              <p>Your PRODUCTHUNT special offer is activated:</p>
              <ul className='list-disc pl-4 space-y-1'>
                <li>
                  Process up to {response.data.usage_stats.video_limit} videos
                </li>
                <li>{response.data.trial_days_left} days of full access</li>
                <li>No credit card required</li>
              </ul>
            </div>
          ),
          duration: 10000,
        });
        setShowPromoDialog(false);
      }
    } catch (error: any) {
      console.error('Error applying promo code:', error);
      toast({
        title: 'Invalid Promo Code',
        description: 'Please check your code and try again',
        variant: 'destructive',
      });
    } finally {
      setIsApplyingPromo(false);
    }
  };

  const getStatusMessage = (status: string) => {
    switch (status) {
      case 'pending':
        return 'Queued your video...';
      case 'downloading':
        return 'Watching the video...';
      case 'slicing':
        return 'Slicing and dicing...';
      case 'transcribing':
        return 'Transcribing magic...';
      case 'nuggetsing':
        return 'Frying the best nuggets...';
      case 'packing':
        return 'Final checks...';
      case 'done':
        return 'Ta-da!';
      default:
        return 'Cooking Golden Nuggets...';
    }
  };

  const fetchRecentVideos = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.get('/api/mctube/my', {
        headers: { Authorization: `Bearer ${token}` },
      });

      setRecentVideos(response.data);

      // If we have a video that's done processing, stop loading
      if (
        youtubeVideoId &&
        response.data.some(
          (v: Video) => v.id === youtubeVideoId && v.status === 'done'
        )
      ) {
        setIsLoading(false);
      }
    } catch (error) {
      console.error('Error fetching recent videos:', error);
    }
  };

  useEffect(() => {
    fetchRecentVideos();
  }, []);

  useEffect(() => {
    let pollInterval: NodeJS.Timeout;

    const shouldPoll = () => {
      const hasProcessingVideos = recentVideos.some(
        (video) => !['done', 'error'].includes(video.status)
      );
      return isLoading || hasProcessingVideos;
    };

    if (shouldPoll()) {
      pollInterval = setInterval(fetchRecentVideos, 3000);
    }

    return () => {
      if (pollInterval) {
        clearInterval(pollInterval);
      }
    };
  }, [isLoading, recentVideos]);

  // Get the processing video for status display
  const processingVideo = youtubeVideoId
    ? recentVideos.find((v) => v.id === youtubeVideoId)
    : null;

  const orderNuggets = async (url: string) => {
    if (url === '') {
      toast({
        title: 'Error',
        description: 'Please enter a YouTube video URL',
        variant: 'destructive',
      });
      return;
    }

    const savedCurrentLink = currentLink;

    try {
      setIsLoading(true);
      setYoutubeVideoId(null);
      setCurrentLink('');

      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.post(
        '/api/mctube',
        { url: url },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      if (response.data.status !== 'ok') {
        throw new Error('Something went wrong');
      }

      setYoutubeVideoId(response.data.youtube_video_id);

      // Show appropriate toast messages
      if (response.data.is_new_trial) {
        toast({
          title: '🎉 Trial Started!',
          description: (
            <div className='space-y-2'>
              <p className='font-medium text-primary'>
                Welcome to nFactorial Nuggets!
              </p>
              <p>Your PRODUCTHUNT special offer is activated:</p>
              <ul className='list-disc pl-4 space-y-1'>
                <li>
                  Process up to {response.data.usage_stats.video_limit} videos
                </li>
                <li>{response.data.trial_days_left} days of full access</li>
                <li>No credit card required</li>
              </ul>
            </div>
          ),
          duration: 10000,
        });
      } else if (response.data.videos_left === 1) {
        toast({
          title: 'Last Video Available',
          description: (
            <div className='space-y-2'>
              <p>This is your last available video in the free trial.</p>
              <StripeSubscribeButton
                priceId={YOUTUBE_PRICE_ID}
                className='mt-2 w-full'
              >
                Buy additional 10 for $19.99
              </StripeSubscribeButton>
            </div>
          ),
          duration: 10000,
        });
      } else if (response.data.videos_left > 0) {
        toast({
          title: 'Processing Started',
          description: `You have ${response.data.videos_left} videos left${
            response.data.trial_days_left
              ? ` in your trial (${response.data.trial_days_left} days remaining)`
              : ''
          }.`,
        });
      }

      // Fetch videos immediately to get the new one
      fetchRecentVideos();
    } catch (error: any) {
      setCurrentLink(savedCurrentLink);

      console.error('Error processing video:', error);
      setIsLoading(false);

      if (error.response?.status === 402) {
        const errorData = error.response.data.detail;
        if (errorData.trial_required) {
          showWelcomeToast(YOUTUBE_PRICE_ID, 'en');
        } else if (errorData.trial_expired) {
          showTrialExpiredToast(YOUTUBE_PRICE_ID, 'en');
        } else if (errorData.limit_reached) {
          showLimitReachedToast(YOUTUBE_PRICE_ID, 'en');
        } else {
          toast({
            title: 'Error',
            description: `${error.response.data.detail.message}`,
            variant: 'destructive',
          });
        }
      } else {
        toast({
          title: 'Error',
          variant: 'destructive',
          description:
            error.response?.data?.detail?.message ||
            error.response?.data?.detail ||
            error.message,
          duration: 5000,
        });
      }
    }
  };

  return (
    <div className='min-h-screen flex flex-col flex-grow'>
      <Header title='nFactorial Nuggets' />

      <main className='flex-grow px-4 py-8'>
        <div className='max-w-6xl mx-auto'>
          {/* Hero Section */}
          <div className='text-center mb-12'>
            <h1 className='text-4xl font-bold mb-4 text-foreground'>
              Golden Nuggets from YouTube Podcasts
            </h1>
            <p className='text-xl text-muted-foreground mb-8 max-w-2xl mx-auto'>
              Paste a YouTube link (podcast, lecture, interview), and we’ll
              produce the list of AI-curated “golden nuggets” from the video —
              surprising, thought-provoking, high insight density, anti-cliché
              quotes.
            </p>
          </div>

          {/* Latest Generated Video Button */}
          {/* <div className='text-center mb-12'>
            <Link href='/youtube/latest'>
              <Button className='w-full h-12 text-lg bg-secondary text-secondary-foreground hover:bg-secondary/90'>
								Discover Recent Nuggets
              </Button>
            </Link>
          </div> */}

          {/* Input Section */}
          <div className='max-w-2xl mx-auto mb-16'>
            <div className='bg-card p-6 rounded-xl border border-border'>
              <Input
                className='mb-4 h-12 text-lg bg-input text-foreground'
                placeholder='Paste your YouTube video link here'
                onChange={(e) => setCurrentLink(e.target.value)}
                value={currentLink}
                disabled={isLoading}
                onKeyUp={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    orderNuggets(currentLink);
                  }
                }}
              />
              <Button
                onClick={() => orderNuggets(currentLink)}
                disabled={isLoading}
                className='w-full h-12 text-lg bg-primary text-primary-foreground hover:bg-primary/90'
              >
                {isLoading ? (
                  <>
                    <Loader2 className='mr-2 h-5 w-5 animate-spin' />
                    {processingVideo
                      ? getStatusMessage(processingVideo.status)
                      : 'Processing...'}
                  </>
                ) : (
                  'Get Golden Nuggets'
                )}
              </Button>
              <div className='flex w-full justify-center mt-4'>
                <Link
                  href='/youtube/latest'
                  className='text-blue-500 hover:underline'
                >
                  Discover Recent Nuggets
                </Link>
              </div>
            </div>
          </div>

          {/* ETA Section */}
          {processingVideo &&
            processingVideo.status !== 'done' &&
            processingVideo.eta && (
              <div className='text-center mb-12'>
                <p className='text-lg text-foreground font-semibold'>
                  It will take about {processingVideo.eta}. We will send you an
                  email.
                </p>
              </div>
            )}

          {/* Recent Videos Grid */}
          {recentVideos.length > 0 && (
            <div className='max-w-6xl mx-auto mb-16'>
              <h2 className='text-2xl font-bold mb-6 text-foreground'>
                Your Recent Videos
              </h2>
              <div
                className={`grid gap-6 ${
                  recentVideos.length === 1
                    ? 'grid-cols-1 max-w-md mx-auto'
                    : recentVideos.length === 2
                      ? 'grid-cols-1 md:grid-cols-2 max-w-2xl mx-auto'
                      : 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3'
                }`}
              >
                {recentVideos.map((video) => (
                  <div
                    key={video.id}
                    className='w-full'
                  >
                    <YoutubeVideoCard video={video} />
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Product Hunt Badge */}
          <div className='flex justify-center mb-12'>
            <Link
              href='https://www.producthunt.com/posts/nfactorial-nuggets?embed=true&utm_source=badge-featured&utm_medium=badge&utm_souce=badge-nfactorial&#0045;nuggets'
              target='_blank'
            >
              <img
                src='https://api.producthunt.com/widgets/embed-image/v1/featured.svg?post_id=785525&theme=light&t=1737619819141'
                alt='nFactorial&#0032;Nuggets - Golden&#0032;Nuggets&#0032;from&#0032;YouTube&#0032;Podcasts | Product Hunt'
                style={{ width: '250px', height: '54px' }}
                width='250'
                height='54'
              />
            </Link>
          </div>

          {/* Features Section */}
          {false && !isLoading && recentVideos.length === 0 && (
            <>
              {/* Features Grid */}
              <div className='grid md:grid-cols-3 gap-8 mb-16'>
                {[
                  {
                    icon: <Clock className='w-6 h-6 text-blue-400' />,
                    title: 'Time-Saving',
                    description:
                      'Get 10 curated highlights per hour of content',
                  },
                  {
                    icon: <BookOpen className='w-6 h-6 text-blue-400' />,
                    title: 'Clean Transcripts',
                    description: 'Error-free transcripts without filler words',
                  },
                  {
                    icon: <Check className='w-6 h-6 text-blue-400' />,
                    title: 'Insight Extraction',
                    description:
                      'AI-powered analysis to extract valuable insights',
                  },
                ].map((feature, index) => (
                  <Card
                    key={index}
                    className='border border-border bg-card'
                  >
                    <CardContent className='pt-6'>
                      <div className='flex items-center mb-4'>
                        <div className='bg-accent p-3 rounded-lg'>
                          {feature.icon}
                        </div>
                      </div>
                      <h3 className='text-xl font-semibold mb-2 text-card-foreground'>
                        {feature.title}
                      </h3>
                      <p className='text-muted-foreground'>
                        {feature.description}
                      </p>
                    </CardContent>
                  </Card>
                ))}
              </div>

              {/* Pricing Section */}
              <div className='bg-card p-8 rounded-xl border border-border max-w-2xl mx-auto'>
                <div className='text-center mb-6'>
                  <h2 className='text-2xl font-bold mb-2 text-card-foreground'>
                    Simple, Transparent Pricing
                  </h2>
                  <p className='text-muted-foreground'>
                    $19.99/month after trial
                  </p>
                </div>
                <ul className='space-y-4 mb-6'>
                  {[
                    'Unlimited video processing',
                    'Clean transcript generation',
                    'AI-powered insight extraction',
                    'Priority processing queue',
                    'Advanced analytics',
                  ].map((feature, index) => (
                    <li
                      key={index}
                      className='flex items-center text-card-foreground'
                    >
                      <Check className='w-5 h-5 text-primary mr-2' />
                      <span>{feature}</span>
                    </li>
                  ))}
                </ul>
                <div className='text-center space-y-2'>
                  <p className='text-muted-foreground'>
                    Start with your first video above to begin your trial
                  </p>
                </div>
              </div>
            </>
          )}
        </div>
      </main>
      <Dialog
        open={showPromoDialog}
        onOpenChange={setShowPromoDialog}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Enter Promo Code</DialogTitle>
            <DialogDescription>
              Enter your promo code to activate your free trial
            </DialogDescription>
          </DialogHeader>
          <div className='space-y-4 py-4'>
            <div className='space-y-2'>
              <Label>Promo Code</Label>
              <Input
                id='promocode'
                placeholder='Enter your code'
                value={promoCode}
                onChange={(e) => setPromoCode(e.target.value)}
              />
            </div>
            <Button
              onClick={applyPromoCode}
              className='w-full'
              disabled={isApplyingPromo}
            >
              {isApplyingPromo ? (
                <>
                  <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                  Applying...
                </>
              ) : (
                'Apply Code'
              )}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default YoutubePage;
