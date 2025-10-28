// oauth.tsx
'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { toast } from '@/hooks/use-toast';
import { BACKEND_URL } from '@/services';

const OAuthCallback = () => {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [hasFetched, setHasFetched] = useState(false);

  useEffect(() => {
    if (hasFetched) return;
    setHasFetched(true);

    const code = searchParams.get('code');
    const state = searchParams.get('state');

    if (code && state) {
      let redirectPath = '/';
      try {
        const decodedState = decodeURIComponent(state);
        const stateData = JSON.parse(decodedState);
        if (stateData.redirect) {
          redirectPath = stateData.redirect;
        }
      } catch (error) {
        console.error('Error parsing state:', error);
      }

      fetch(BACKEND_URL + '/api/google/callback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, state }),
      })
        .then((res) => res.json())
        .then((data) => {
          if (data.message) {
            toast({
              title: 'Authentication Successful',
              description: 'You are now authenticated with Google.',
            });
            router.push(redirectPath);
          } else {
            throw new Error('Token exchange failed');
          }
        })
        .catch((err) => {
          console.error('Error exchanging token:', err);
          toast({
            title: 'Error',
            description: 'Failed to exchange token with Google.',
          });
          router.push('/');
        });
    } else {
      toast({
        title: 'Error',
        description: 'Authorization code not found.',
      });
      router.push('/');
    }
  }, [hasFetched, router, searchParams]);

  return (
    <div className='flex items-center justify-center h-screen w-full'>
      <div className='animate-spin rounded-full h-16 w-16 border-t-4 border-blue-500 border-solid'></div>
      <span className='ml-4 text-lg font-medium'>
        Processing authentication... Please wait.
      </span>
    </div>
  );
};

export default OAuthCallback;
