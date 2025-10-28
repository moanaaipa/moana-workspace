import { useState, useEffect } from 'react';
import { Button } from '../ui/button';
import { Zap, ChevronDown, ChevronUp } from 'lucide-react';
import Link from 'next/link';
import { useAuth } from '@clerk/nextjs';
import { getSubscriptionStatus } from '@/services/subscriptions';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';

interface SidebarMenuUsageProps {
  className?: string;
}

const SidebarMenuUsage = ({ className }: SidebarMenuUsageProps) => {
  const [subscriptionData, setSubscriptionData] = useState<any>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isOpen, setIsOpen] = useState(false);
  const { getToken } = useAuth();

  useEffect(() => {
    const fetchSubscription = async () => {
      try {
        const token = await getToken({
          template: 'base',
          leewayInSeconds: 300,
        });
        if (!token) {
          throw new Error('Unauthorized');
        }
        const data = await getSubscriptionStatus(token);
        setSubscriptionData(data);
      } catch (error) {
        console.error('Failed to fetch subscription status:', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchSubscription();
  }, [getToken]);

  const getAgentDisplayName = (agentType: string) => {
    switch (agentType) {
      case 'q/a':
        return 'Research Agent';
      case 'youtube':
        return 'YouTube Agent';
      case 'lecture':
        return 'Lecture Agent';
      case 'librarian':
        return 'Librarian Agent';
      case 'calls':
        return 'Sales Agent';
      default:
        return agentType;
    }
  };

  const renderAgentUsage = (agent: any) => {
    const displayName = getAgentDisplayName(agent.agentType);

    if (agent.agentType === 'q/a') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>{displayName}</div>
          <div className='text-xs text-muted-foreground space-y-0.5'>
            <div className='flex justify-between'>
              <span>Shallow Search:</span>
              <span className='font-mono'>
                {agent.usage.shallowSearchUsed} /{' '}
                {agent.limits.shallowSearchLimit}
              </span>
            </div>
            <div className='flex justify-between'>
              <span>Deep Search:</span>
              <span className='font-mono'>
                {agent.usage.deepSearchUsed} / {agent.limits.deepSearchLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }

    if (agent.agentType === 'table') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>{displayName}</div>
          <div className='text-xs text-muted-foreground'>
            <div className='flex justify-between'>
              <span>Files uploaded:</span>
              <span className='font-mono'>
                {agent.usage.filesUploaded} / {agent.limits.filesUploadLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }

    if (agent.agentType === 'youtube') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>{displayName}</div>
          <div className='text-xs text-muted-foreground'>
            <div className='flex justify-between'>
              <span>Videos Created:</span>
              <span className='font-mono'>
                {agent.usage.videosCreated} / {agent.limits.youtubeVideoLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }

    if (agent.agentType === 'lecture') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>{displayName}</div>
          <div className='text-xs text-muted-foreground'>
            <div className='flex justify-between'>
              <span>Videos Created:</span>
              <span className='font-mono'>
                {agent.usage.videosCreated} / {agent.limits.lectureVideoLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }

    if (agent.agentType === 'librarian') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>{displayName}</div>
          <div className='text-xs text-muted-foreground'>
            <div className='flex justify-between'>
              <span>Total input pages uploaded:</span>
              <span className='font-mono'>
                {agent.usage.inputFilesPagesUploaded} /{' '}
                {agent.limits.inputFilesPagesLimit}
              </span>
            </div>
            <div className='flex justify-between'>
              <span>Total question pages uploaded:</span>
              <span className='font-mono'>
                {agent.usage.questionFilesPagesUploaded} /{' '}
                {agent.limits.questionFilesPagesLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }

    if (agent.agentType === 'hr') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>HR Agent</div>
          <div className='text-xs text-muted-foreground'>
            <div className='flex justify-between'>
              <span>Messages sent:</span>
              <span className='font-mono'>
                {agent.usage.chatMessagesSent} /{' '}
                {agent.limits.chatMessagesLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }

    if (agent.agentType === 'oleg') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>Data Analyst</div>
          <div className='text-xs text-muted-foreground'>
            <div className='flex justify-between'>
              <span>Messages sent:</span>
              <span className='font-mono'>
                {agent.usage.chatMessagesSent} /{' '}
                {agent.limits.chatMessagesLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }

    if (agent.agentType === 'elvira') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>Kaspi Analyst</div>
          <div className='text-xs text-muted-foreground'>
            <div className='flex justify-between'>
              <span>Messages sent:</span>
              <span className='font-mono'>
                {agent.usage.chatMessagesSent} /{' '}
                {agent.limits.chatMessagesLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }

    if (agent.agentType === 'recruiter') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>Recruiter Agent</div>
          <div className='text-xs text-muted-foreground'>
            <div className='flex justify-between'>
              <span>Candidates uploaded:</span>
              <span className='font-mono'>
                {agent.usage.candidatesUploaded} /{' '}
                {agent.limits.candidatesUploadLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }

    if (agent.agentType === 'calls') {
      return (
        <div className='space-y-1'>
          <div className='text-sm font-medium text-white'>Sales Agent</div>
          <div className='text-xs text-muted-foreground'>
            <div className='flex justify-between'>
              <span>Candidates uploaded:</span>
              <span className='font-mono'>
                {agent.usage.mediaUploaded} / {agent.limits.mediaUploadLimit}
              </span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  if (isLoading) {
    return (
      <div className='w-full p-4 bg-gray-800/50 rounded-md animate-pulse'>
        <div className='h-4 bg-gray-700 rounded w-3/4 mb-2'></div>
        <div className='h-4 bg-gray-700 rounded w-1/2 mb-1'></div>
        <div className='h-4 bg-gray-700 rounded w-1/2'></div>
      </div>
    );
  }

  return (
    <Collapsible
      open={isOpen}
      onOpenChange={setIsOpen}
      className={`${className} w-full border rounded-md bg-gray-900/50 border-border`}
    >
      <CollapsibleTrigger className='flex items-center justify-between w-full p-4'>
        <div className='flex items-center'>
          <Zap className='text-yellow-400 h-4 w-4 mr-2' />
          <h3 className='font-semibold text-white'>Usage Limits</h3>
        </div>
        {isOpen ? (
          <ChevronUp className='h-4 w-4 text-muted-foreground' />
        ) : (
          <ChevronDown className='h-4 w-4 text-muted-foreground' />
        )}
      </CollapsibleTrigger>

      <CollapsibleContent>
        <div className='px-4 pb-4 space-y-4'>
          {subscriptionData?.agents.map((agent: any, index: number) => (
            <div
              key={index}
              className='p-3 rounded-md bg-gray-800/50 border border-border'
            >
              {renderAgentUsage(agent)}
            </div>
          ))}

          <Button
            asChild
            variant='outline'
            size='sm'
            className='w-full mt-3 font-semibold'
          >
            <Link href='/pricing'>View Plans & Upgrade</Link>
          </Button>
        </div>
      </CollapsibleContent>
    </Collapsible>
  );
};

export default SidebarMenuUsage;
