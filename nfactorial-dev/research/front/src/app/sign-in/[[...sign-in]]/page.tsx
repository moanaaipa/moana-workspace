'use client';
import { SignIn } from '@clerk/nextjs';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import Image from 'next/image';
import { useEffect, useState } from 'react';
import YoutubeVideoCard from '@/components/youtube-video-card';
import { Video } from '@/types/video';
import backendApiInstance from '@/services';
import { Loader2 } from 'lucide-react';

const agentFeedback = [
  {
    agentName: 'AI investor agent for searching 240+ companies from YC S24',
    comment:
      'This tool is a fantastic resource for investors prepping for YC S24 Demo Day! The ability to quickly query information like serial founders and alumni networks is incredibly useful for making informed decisions. I also appreciate the option for a more detailed, researched answer, which adds depth to the insights while balancing speed.',
    author: 'Zoe Vivian',
    role: 'Co-founder',
    company: 'NeuroPulse',
    source: 'ProductHunt',
    image:
      'https://ph-avatars.imgix.net/7264479/23944898-93e7-46d0-b338-11080a6cd332.png?auto=compress&codec=mozjpeg&cs=strip&auto=format&w=120&h=120&fit=crop&dpr=1',
  },
];

interface Feedback {
  agentName: string;
  comment: string;
  author: string;
  role: string;
  company: string;
  source: string;
  image: string;
}

const FeedbackCard = ({ feedback }: { feedback: Feedback }) => (
  <Card className='max-w-md w-full rounded-xl shadow-2xl transform rotate-2 hover:rotate-0 transition-transform duration-300 backdrop-blur-sm bg-secondary/30'>
    <CardHeader className='pb-2'>
      <h4 className='text-lg font-semibold'>{feedback.agentName}</h4>
    </CardHeader>
    <CardContent className='pt-0'>
      <p className='text-sm font-medium mb-4'>&quot;{feedback.comment}&quot;</p>
      <div className='flex items-center'>
        <div className='flex-shrink-0'>
          <Image
            className='w-10 h-10 rounded-full'
            src={feedback.image}
            alt={feedback.author}
            width={40}
            height={40}
          />
        </div>
        <div className='ml-3'>
          <p className='text-sm font-medium'>{feedback.author}</p>
          <p className='text-xs text-muted-foreground'>
            {feedback.role}, {feedback.company}
          </p>
        </div>
      </div>
    </CardContent>
  </Card>
);

const AuthPage = () => {
  const [note, setNote] = useState<string | null>(null);
  const [didCheckWindow, setDidCheckWindow] = useState(false);
  const [isDebug, setIsDebug] = useState(false);
  const [ua, setUa] = useState<string | null>(null);
  const [showYoutube, setShowYoutube] = useState<boolean>(false);

  const [isLoading, setIsLoading] = useState(false);
  const [videos, setVideos] = useState<Video[]>([]);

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
    }
  };

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const localUa = window.navigator.userAgent;
      setUa(localUa);
      if (
        localUa.includes('FBID/phone') ||
        localUa.includes('Instagram') ||
        localUa.includes('LinkedIn')
      ) {
        setNote('Please use an external browser to sign in or sign up.');
      }
    }

    let redirectUrl = null;
    if (typeof window !== 'undefined') {
      const urlParams = new URLSearchParams(window.location.search);
      redirectUrl = urlParams.get('redirect_url');
      if (redirectUrl?.endsWith('/youtube')) {
        setShowYoutube(true);
      }
    }

    listVideos();
    setDidCheckWindow(true);
  }, []);

  return (
    <div className='flex min-h-screen bg-background text-foreground'>
      <div className='flex flex-col justify-center flex-1 px-4 py-12 sm:px-6 lg:flex-none lg:px-20 xl:px-24'>
        <div className='w-full max-w-sm mx-auto lg:w-96'>
          <div
            className='flex justify-center align-center flex-col'
            onClick={() => setIsDebug((prev) => !prev)}
          >
            {/* <Image
              src='/logo200.png'
              alt='Logo'
              className='w-15 h-15 self-center'
              width={40}
              height={40}
            /> */}
            <h2 className='mt-6 text-3xl font-bold tracking-tight self-center'>
              Welcome!
            </h2>
            {isDebug && ua && <p className='p-4 text-center'>{ua}</p>}
          </div>
          <div className='mt-4'>{note ? note : <SignIn path='/sign-in' />}</div>
        </div>
      </div>

      <div className='relative flex-1 hidden w-0 lg:block bg-gradient-to-br from-primary to-secondary overflow-hidden'>
        <div className='absolute inset-0 flex flex-col items-center justify-center z-10'>
          {!showYoutube && (
            <div className='absolute top-10 right-10 w-8 h-8 bg-blue-500 rounded-full opacity-50'></div>
          )}
          {!showYoutube && (
            <div className='absolute bottom-20 left-10 w-6 h-6 bg-indigo-500 rounded-full opacity-50'></div>
          )}
          {!showYoutube && (
            <div className='absolute top-1/4 left-1/4 w-4 h-4 bg-purple-500 rounded-full opacity-30'></div>
          )}

          {didCheckWindow &&
            (showYoutube ? (
              <main
                className={
                  'flex flex-grow flex-col items-center overflow-auto bg-background h-[90vh] p-4 w-full' +
                  (isLoading ? ' justify-center' : '')
                }
              >
                {isLoading && (
                  <div className='flex w-full justify-center'>
                    <Loader2 className='h-10 w-10 animate-spin text-blue-500' />
                  </div>
                )}
                <div className='container grid grid-cols-3 gap-4'>
                  {videos.map((video, idx) => (
                    <YoutubeVideoCard
                      key={idx}
                      video={video}
                    />
                  ))}
                </div>
              </main>
            ) : (
              <>
                <h3 className='text-xl font-semibold text-center mb-6 text-white'>
                  What our customers are using nFactorial Research for
                </h3>

                <div className='space-y-4 max-w-md'>
                  {agentFeedback.map((feedback, idx) => (
                    <FeedbackCard
                      key={idx}
                      feedback={feedback}
                    />
                  ))}
                </div>
              </>
            ))}
        </div>
      </div>
    </div>
  );
};

export default AuthPage;
