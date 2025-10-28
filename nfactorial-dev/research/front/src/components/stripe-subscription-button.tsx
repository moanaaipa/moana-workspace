'use client';

import React from 'react';
import { Button } from '@/components/ui/button';
import { loadStripe } from '@stripe/stripe-js';
import backendApiInstance from '@/services';
import { useUser } from '@clerk/nextjs';
import { useToast } from '@/hooks/use-toast';

interface StripeSubscribeButtonProps {
  priceId: string;
  className?: string;
  children?: React.ReactNode;
  successUrl?: string;
  cancelUrl?: string;
}

const StripeSubscribeButton: React.FC<StripeSubscribeButtonProps> = ({
  priceId,
  className,
  children = 'Subscribe',
  successUrl,
  cancelUrl,
}) => {
  const { user } = useUser();
  const { toast } = useToast();
  const [isLoading, setIsLoading] = React.useState(false);

  const handleSubscribe = async () => {
    if (!user) {
      toast({
        title: 'Authentication required',
        description: 'Please sign in to subscribe',
        variant: 'destructive',
      });
      return;
    }

    setIsLoading(true);
    try {
      // Get current URL for default success/cancel URLs
      const currentUrl =
        typeof window !== 'undefined' ? window.location.href : '';

      const response = await backendApiInstance.post(
        '/api/stripe/create-checkout-session',
        {
          clerk_user_id: user.id,
          price_id: priceId,
          user_email: user.emailAddresses[0].emailAddress,
          success_url: successUrl || `${currentUrl}?success=true`,
          cancel_url: cancelUrl || currentUrl,
        }
      );

      if (response.status !== 200) {
        throw new Error('Failed to create checkout session');
      }

      // Get the URL from the session
      const { url } = response.data;

      // Open the checkout URL in a new tab
      if (url) {
        window.open(url, '_blank');
      } else {
        throw new Error('No checkout URL received');
      }
    } catch (error) {
      console.error('Error:', error);
      toast({
        title: 'Error',
        description: 'Failed to start subscription process. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Button
      onClick={handleSubscribe}
      className={className}
      variant='default'
      disabled={isLoading}
    >
      {isLoading ? 'Loading...' : children}
    </Button>
  );
};

export default StripeSubscribeButton;
