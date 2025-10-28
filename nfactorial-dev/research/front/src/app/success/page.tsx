'use client';

import React, { useEffect, useState } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { CheckCheckIcon, Loader2 } from 'lucide-react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useAuth } from '@clerk/nextjs';
import { toast } from '@/hooks/use-toast';
import { AgentDetails, getSubscriptionStatus } from '@/services/subscriptions';

const getAgentDisplayName = (agentType: string) => {
  const names: Record<string, string> = {
    oleg: 'Data Analyst',
    elvira: 'Customer Service',
    librarian: 'Librarian',
    hr: 'HR Assistant',
    recruiter: 'Recruiter',
    calls: 'Calls Analyst',
    youtube: 'YouTube Assistant',
    lecture: 'Lecture Assistant',
    'q/a': 'Q&A Assistant',
  };
  return names[agentType] || agentType;
};

const formatUsageInfo = (agent: AgentDetails) => {
  const items = [];

  if (agent.limits.chatMessagesLimit) {
    items.push(
      `${agent.limits.chatMessagesLimit - (agent.usage.chatMessagesSent || 0)} messages`
    );
  }
  if (agent.limits.inputFilesPagesLimit) {
    items.push(
      `${agent.limits.inputFilesPagesLimit - (agent.usage.input_files_pages_uploaded || 0)} input pages`
    );
  }
  if (agent.limits.questionFilesPagesLimit) {
    items.push(
      `${agent.limits.questionFilesPagesLimit - (agent.usage.question_files_pages_uploaded || 0)} question pages`
    );
  }
  if (agent.limits.candidatesUploadLimit) {
    items.push(
      `${agent.limits.candidatesUploadLimit - (agent.usage.candidatesUploaded || 0)} candidates`
    );
  }
  if (agent.limits.mediaUploadLimit) {
    items.push(
      `${agent.limits.mediaUploadLimit - (agent.usage.mediaUploaded || 0)} media files`
    );
  }
  if (agent.limits.youtubeVideoLimit) {
    items.push(
      `${agent.limits.youtubeVideoLimit - (agent.usage.videosCreated || 0)} videos`
    );
  }
  if (agent.limits.lectureVideoLimit) {
    items.push(
      `${agent.limits.lectureVideoLimit - (agent.usage.videosCreated || 0)} videos`
    );
  }
  if (agent.limits.shallowSearchLimit) {
    items.push(
      `${agent.limits.shallowSearchLimit - (agent.usage.shallowSearchUsed || 0)} shallow searches`
    );
  }
  if (agent.limits.deepSearchLimit) {
    items.push(
      `${agent.limits.deepSearchLimit - (agent.usage.deepSearchUsed || 0)} deep searches`
    );
  }

  return items;
};

const PaymentSuccess = () => {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { getToken } = useAuth();
  const [loading, setLoading] = useState(true);
  const [agentDetails, setAgentDetails] = useState<AgentDetails | null>(null);

  useEffect(() => {
    const fetchSubscriptionStatus = async () => {
      try {
        const token = await getToken();
        if (!token) throw new Error('No authentication token');

        const status = await getSubscriptionStatus(token);
        const agentType = searchParams.get('agent_type');

        if (agentType) {
          const agent = status.agents.find((a) => a.agentType === agentType);
          if (agent) {
            setAgentDetails(agent);
          }
        }
      } catch (error) {
        console.error('Error fetching subscription status:', error);
        toast({
          title: 'Error',
          description: 'Failed to fetch subscription details',
          variant: 'destructive',
        });
      } finally {
        setLoading(false);
      }
    };

    fetchSubscriptionStatus();

    const timer = setTimeout(() => {
      router.push('/');
    }, 10000);

    return () => clearTimeout(timer);
  }, [router, getToken, searchParams]);

  if (loading) {
    return (
      <div className='min-h-screen bg-zinc-950 flex items-center justify-center p-4'>
        <Loader2 className='h-8 w-8 animate-spin text-primary' />
      </div>
    );
  }

  return (
    <div className='min-h-screen bg-zinc-950 flex items-center justify-center p-4'>
      <Card className='w-full max-w-md bg-zinc-950 border-zinc-800'>
        <CardContent className='flex flex-col items-center justify-center space-y-6 pt-6'>
          <div className='rounded-full bg-zinc-900 p-3'>
            <CheckCheckIcon className='w-6 h-6 text-primary' />
          </div>

          <div className='text-center space-y-4'>
            <h2 className='text-2xl font-semibold text-white'>
              Payment successful
            </h2>
            {agentDetails && (
              <>
                <p className='text-zinc-400'>
                  Thank you for subscribing to{' '}
                  {getAgentDisplayName(agentDetails.agentType)}!
                </p>
                <div className='space-y-2'>
                  <p className='text-zinc-400'>Your new limits:</p>
                  <ul className='text-primary space-y-1'>
                    {formatUsageInfo(agentDetails).map((item, index) => (
                      <li key={index}>{item}</li>
                    ))}
                  </ul>
                </div>
              </>
            )}
            <p className='text-zinc-500 text-sm'>
              Redirecting to home page in a few seconds...
            </p>
          </div>

          <Button
            className='w-full bg-blue-600 hover:bg-blue-700'
            onClick={() => router.push('/')}
            variant={'default'}
          >
            Continue
          </Button>
        </CardContent>
      </Card>
    </div>
  );
};

export default PaymentSuccess;
