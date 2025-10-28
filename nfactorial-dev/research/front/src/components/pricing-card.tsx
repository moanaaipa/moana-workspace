'use client';

import React from 'react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { CheckCircle2 } from 'lucide-react';
import { cn } from '@/lib/utils';
import StripeSubscribeButton from './stripe-subscription-button';
import { PricingPlan } from '@/types/pricing';
import { useRouter } from 'next/navigation';

interface PricingCardProps {
  plan: PricingPlan & {
    usage?: {
      trialDays: number;
      trialLimit: string;
      purchaseBlock: string;
    };
  };
  className?: string;
  isHighlighted?: boolean;
}

export function PricingCard({
  plan,
  className,
  isHighlighted = false,
}: PricingCardProps) {
  const router = useRouter();
  const isOneTime = plan.type === 'one-time';

  return (
    <Card
      className={cn(
        'flex flex-col p-6 hover:shadow-lg transition-all duration-200 h-full',
        isHighlighted && 'border-primary shadow-md',
        className
      )}
    >
      {/* Header */}
      <div className='flex gap-3 mb-4'>
        <div className='p-2 h-fit rounded-lg bg-primary/5 flex-shrink-0'>
          {React.cloneElement(plan.icon as React.ReactElement, {
            className: 'h-5 w-5 text-primary',
          })}
        </div>
        <div className='space-y-1'>
          <h3 className='font-semibold text-base'>{plan.name}</h3>
          <p className='text-sm text-muted-foreground'>{plan.description}</p>
        </div>
      </div>

      {/* Pricing */}
      <div className='mt-2 mb-6'>
        <div className='flex items-baseline gap-1 flex-wrap'>
          <span className='text-3xl font-bold'>
            $
            {typeof plan.price === 'number'
              ? plan.price.toFixed(2)
              : plan.price}
          </span>
          {isOneTime && plan.usage?.purchaseBlock && (
            <span className='text-sm text-muted-foreground'>
              per {plan.usage.purchaseBlock}
            </span>
          )}
        </div>
        {plan.usage && plan.usage.trialDays > 0 && (
          <div className='mt-2'>
            <Badge variant='secondary'>
              {plan.usage.trialDays} days free trial
            </Badge>
            {plan.usage.trialLimit && (
              <p className='text-sm text-muted-foreground mt-1'>
                {plan.usage.trialLimit} included
              </p>
            )}
          </div>
        )}
      </div>

      {/* Features */}
      <div className='flex-1 space-y-3 mb-6'>
        {plan.features?.map((feature, index) => (
          <div
            key={index}
            className='flex items-start gap-2'
          >
            <CheckCircle2 className='h-4 w-4 text-primary/70 flex-shrink-0 mt-1' />
            <span className='text-sm text-muted-foreground'>
              {feature.title}
            </span>
          </div>
        ))}
      </div>

      {/* CTA */}
      {plan.priceId ? (
        <StripeSubscribeButton
          priceId={plan.priceId}
          className='w-full bg-primary hover:bg-primary/90'
        >
          Get Started
        </StripeSubscribeButton>
      ) : (
        <Button
          className='w-full'
          onClick={() => router.push('/')}
        >
          Try Now
        </Button>
      )}
    </Card>
  );
}
