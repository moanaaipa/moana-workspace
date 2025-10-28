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

    const saveToken = (token: {
      expires_in: number;
      access_token: string;
      refresh_token: string;
    }) => {
      const currentTime = Date.now(); // Current time in milliseconds
      const expiryTime = currentTime + token.expires_in * 1000; // Calculate expiry time
      localStorage.setItem('oauthToken', token.access_token);
      localStorage.setItem('expiryTime', expiryTime.toString());
    };

    if (code && state) {
      // Decode and parse the state parameter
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

      fetch(BACKEND_URL + '/api/google_calls/callback', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, state }),
      })
        .then((res) => res.json())
        .then((data) => {
          if (data.access_token) {
            saveToken(data);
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

  return <div>Processing authentication... Please wait.</div>;
};

export default OAuthCallback;
