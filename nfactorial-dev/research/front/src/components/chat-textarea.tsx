'use client';

import { useState, useEffect, useRef } from 'react';
import { Button } from './ui/button';
import { Textarea } from './ui/textarea';
import { Switch } from './ui/switch';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { useRouter } from 'next/navigation';
import { toast } from '@/hooks/use-toast';
import { useAuth } from '@clerk/nextjs';
import { Badge } from './ui/badge';
import { useRightSidebar } from './ui/right-sidebar';
import { AgentType } from '@/services/agents';
import { getSubscriptionStatus } from '@/services/subscriptions';

interface ChatTextareaProps {
  chatReady: boolean;
  inputMessage: string;
  sourcesCount: number;
  isDeepSearch?: boolean;
  setIsDeepSearch?: (isDeepSearch: boolean) => void;
  setInputMessage: (inputMessage: string) => void;
  handleSendMessage: () => void;
  isMessageSending: boolean;
  agentId: string;
  agentType: AgentType;
}

export const ChatTextarea = ({
  chatReady,
  inputMessage,
  sourcesCount,
  isDeepSearch,
  setIsDeepSearch,
  setInputMessage,
  handleSendMessage,
  isMessageSending,
  agentId,
  agentType,
}: ChatTextareaProps) => {
  const { setOpen, setOpenMobile, isMobile } = useRightSidebar();
  const [usageData, setUsageData] = useState<any>(null);
  const router = useRouter();
  const { getToken } = useAuth();
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const fetchUsageData = async () => {
    const token = await getToken({ template: 'base', leewayInSeconds: 300 });
    if (token) {
      try {
        const data = await getSubscriptionStatus(token);
        setUsageData(data);
        return data;
      } catch (error) {
        console.error('Error fetching subscription status:', error);
        toast({
          title: 'Error',
          description: 'Failed to fetch subscription status.',
        });
        return null;
      }
    }
    return null;
  };

  const handleDeepSearchToggle = async () => {
    if (agentType !== AgentType.FURY) return;
    if (!setIsDeepSearch) return;
    const currentUsage = usageData || (await fetchUsageData());

    const deepSearchAgent = currentUsage?.agents.find(
      (agent: any) => agent.agentType === 'q/a'
    );

    if (!deepSearchAgent) {
      toast({
        title: 'Error',
        description: 'No usage data found for this agent.',
      });
      return;
    }

    const deepSearchLeft =
      deepSearchAgent.limits.deepSearchLimit -
      deepSearchAgent.usage.deepSearchUsed;

    if (!isDeepSearch && deepSearchLeft <= 0) {
      toast({
        title: 'Deep Search Limit Reached',
        description: 'You have reached the limit for Deep Search usage.',
      });
      setIsDeepSearch(false);
      router.push('/pricing');
    } else {
      setIsDeepSearch(!isDeepSearch);
    }
  };

  useEffect(() => {
    fetchUsageData();
  }, []);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
    }
  }, [inputMessage]);

  return (
    <div className='relative p-2 bg-[#1A1B1E] rounded-lg border'>
      <Textarea
        ref={textareaRef}
        value={inputMessage}
        onChange={(e) => setInputMessage(e.target.value)}
        onKeyPress={(e) => {
          if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSendMessage();
          }
        }}
        placeholder='Start typing...'
        className='resize-none text-sm bg-[#1A1B1E] border-0 focus:ring-0 focus:outline-none focus:border-transparent pr-24 pb-8 max-h-96 overflow-y-auto'
      />
      <div className='absolute bottom-2 left-2 flex items-center gap-2'>
        <Badge
          onClick={() => {
            setOpen(true);
            if (isMobile) {
              setOpen(false);
              setOpenMobile(true);
            }
          }}
          variant='outline'
          className={`px-3 h-8 text-xs sm:text-sm ${
            chatReady ? 'text-foreground' : 'text-[#5C5F66]'
          }`}
        >
          {sourcesCount} {sourcesCount === 1 ? 'source' : 'sources'}
        </Badge>
      </div>
      <div className='absolute bottom-2 right-2 flex items-center space-x-3'>
        {agentType == AgentType.FURY && (
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <div
                  className='flex items-center space-x-2 rounded-md cursor-pointer p-1'
                  onClick={handleDeepSearchToggle}
                >
                  <span
                    className={`text-xs sm:text-sm ${
                      chatReady ? 'text-gray-400' : 'text-[#5C5F66]'
                    }`}
                  >
                    Deep search
                  </span>
                  <Switch
                    checked={isDeepSearch}
                    disabled={!chatReady}
                    onCheckedChange={handleDeepSearchToggle}
                    className='data-[state=checked]:bg-primary'
                  />
                </div>
              </TooltipTrigger>
              <TooltipContent
                side='top'
                className='max-w-xs'
              >
                <p className='text-xs'>
                  Use Deep Search for advanced results. Processing time may
                  vary.
                </p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        )}
        <Button
          onClick={handleSendMessage}
          disabled={
            inputMessage.trim().length === 0 || isMessageSending || !chatReady
          }
          className='px-4 h-8 text-xs sm:text-sm'
        >
          {isMessageSending ? 'Sending...' : 'Send'}
        </Button>
      </div>
    </div>
  );
};
