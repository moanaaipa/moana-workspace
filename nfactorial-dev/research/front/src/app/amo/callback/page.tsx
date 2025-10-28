// oauth.tsx
'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { BACKEND_URL } from '@/services';

const AmoCallback = () => {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [hasFetched, setHasFetched] = useState(false);

  useEffect(() => {
    if (hasFetched) return;
    setHasFetched(true);

    const code = searchParams.get('code');
    const state = searchParams.get('state');

    if (code && state) {
      fetch(BACKEND_URL + '/api/amo/activate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code, state }),
      })
        .then((res) => res.json())
        .then(() => {
          router.push(`/agent/${state}/settings`);
        })
        .catch((err) => {
          console.error('Error activating AmoCRM:', err);
          router.push('/');
        });
    } else {
      router.push('/');
    }
  }, [hasFetched, router, searchParams]);

  return <div>...</div>;
};

export default AmoCallback;
