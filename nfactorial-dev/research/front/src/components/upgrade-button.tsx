'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { useRouter } from 'next/navigation';
import { useAuth } from '@clerk/nextjs';
import backendApiInstance from '@/services';

interface UpgradeButtonProps {
  priceId: string;
}

export function UpgradeButton({ priceId }: UpgradeButtonProps) {
  const [loading, setLoading] = useState(false);
  const { userId, isLoaded } = useAuth();
  const router = useRouter();

  const handleUpgrade = async () => {
    if (!isLoaded || !userId) return;
    try {
      setLoading(true);
      const response = await backendApiInstance.post(
        '/api/stripe/create-checkout-session/',
        {
          clerk_user_id: userId,
          price_id: priceId,
        }
      );

      const url = response.data.url;
      router.push(url);
    } catch (error) {
      console.error('Error creating checkout session:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Button
      onClick={handleUpgrade}
      className='w-full py-6 text-lg font-semibold'
      variant='default'
      size='lg'
      disabled={loading}
    >
      {loading ? 'Loading...' : 'Subscribe Now'}
    </Button>
  );
}
