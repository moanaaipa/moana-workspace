'use client';

import React from 'react';
import Link from 'next/link';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import popularAgents from '@/data/popularAgents';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { AlertTriangle } from 'lucide-react';
import StripeSubscribeButton from '@/components/stripe-subscription-button';

export default function DiscoverAgents() {
  return (
    <div className='max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-2 gap-5 p-4'>
      {popularAgents.map((agent, index) => (
        <Card
          key={index}
          className='flex flex-col'
        >
          <CardHeader className='p-5 pb-3'>
            <div className='flex flex-col space-y-4'>
              <div className='flex flex-col sm:flex-row items-start gap-4'>
                <div className='flex items-start space-x-4 flex-grow min-w-0'>
                  <div className='w-11 h-11 bg-primary/10 rounded-full flex items-center justify-center flex-shrink-0'>
                    {React.cloneElement(agent.icon as React.ReactElement, {
                      className: 'w-6 h-6 text-primary',
                    })}
                  </div>
                  <div className='min-w-0 flex-grow'>
                    <CardTitle className='break-words'>{agent.name}</CardTitle>
                    <div className='flex flex-col gap-2 mt-2'>
                      <div className='flex flex-wrap items-center gap-2'>
                        <Badge
                          variant='secondary'
                          className='text-sm'
                        >
                          {agent.usage.trialDays} days free trial
                        </Badge>
                        <span className='text-sm text-muted-foreground'>
                          with {agent.usage.trialLimit}
                        </span>
                      </div>
                      <span className='text-sm'>
                        Get additional {agent.usage.purchaseBlock} for $
                        {agent.usage.price.toFixed(2)}
                      </span>
                    </div>
                  </div>
                </div>
                <div className='flex flex-row sm:flex-col gap-2 w-full sm:w-auto'>
                  {agent.priceId && (
                    <StripeSubscribeButton
                      priceId={agent.priceId}
                      className='h-9 flex-1 sm:flex-none'
                    >
                      Buy More
                    </StripeSubscribeButton>
                  )}
                  <Button
                    asChild
                    variant='outline'
                    className='h-9 flex-1 sm:flex-none'
                  >
                    <Link href={agent.link}>Try Now</Link>
                  </Button>
                </div>
              </div>
              <p className='text-sm text-muted-foreground'>
                {agent.description}
              </p>
            </div>
          </CardHeader>

          <CardContent className='p-5 pt-2 space-y-5'>
            <div>
              <h4 className='font-semibold mb-2'>Features</h4>
              <ul className='list-disc pl-5 space-y-1'>
                {agent.features.map((feature, idx) => (
                  <li
                    key={idx}
                    className='text-sm text-muted-foreground'
                  >
                    {feature}
                  </li>
                ))}
              </ul>
            </div>

            <Separator />

            <div>
              <h4 className='font-semibold mb-2'>Target Audience</h4>
              <p className='text-sm text-muted-foreground'>
                {agent.targetAudience}
              </p>
            </div>

            <Separator />

            <div>
              <h4 className='font-semibold mb-2 flex items-center'>
                <AlertTriangle className='w-4 h-4 mr-2 text-yellow-500' />
                Limitations
              </h4>
              <p className='text-sm text-muted-foreground'>
                {agent.limitations}
              </p>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
