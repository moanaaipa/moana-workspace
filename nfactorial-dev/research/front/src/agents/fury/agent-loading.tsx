'use client';
import LoadingSpinner from '@/components/loading-spinner';
import SourcesSidebar from '@/components/sidebar/sources-sidebar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  LeftSidebarTrigger,
  useLeftSidebar,
} from '@/components/ui/left-sidebar';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import { Switch } from '@/components/ui/switch';
import { Textarea } from '@/components/ui/textarea';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { FC } from 'react';
import {
  RightSidebarTrigger,
  useRightSidebar,
} from '@/components/ui/right-sidebar';

interface FuryAgentLoadingProps {
  sources?: any[];
  systemPrompt?: string;
  loadingMessage?: string;
}

const FuryAgentLoading: FC<FuryAgentLoadingProps> = ({
  sources,
  systemPrompt,
  loadingMessage,
}) => {
  const leftSidebar = useLeftSidebar();
  const rightSidebar = useRightSidebar();
  return (
    <>
      <div className='min-h-screen flex flex-col flex-grow overflow-hidden'>
        <header className='relative flex items-center h-16 border-b border-border'>
          <div className='absolute left-4'>
            <LeftSidebarTrigger
              location='header'
              onClick={leftSidebar.toggleSidebar}
              className='w-10 h-10'
            />
          </div>

          <div className='flex-1 flex flex-col items-center justify-center'>
            <>
              <Skeleton className='h-6 w-32 mb-1' /> {/* For title */}
              <Skeleton className='h-4 w-24' /> {/* For name */}
            </>
          </div>
          <div className='absolute right-4'>
            {sources && (
              <RightSidebarTrigger
                location='header'
                onClick={rightSidebar.toggleSidebar}
                className='w-10 h-10'
              />
            )}
          </div>
        </header>
        <div className='flex-1'>
          <div className='flex flex-col items-center justify-center h-full'>
            <LoadingSpinner />
            {loadingMessage && (
              <p className='mt-4 text-sm text-gray-500'>{loadingMessage}</p>
            )}
          </div>
        </div>

        <div className='p-4 space-y-4'>
          <ScrollArea>
            <div className='flex space-x-3 pb-2'>
              <Skeleton className='h-9 w-[120px] rounded-full' />
              <Skeleton className='h-9 w-[160px] rounded-full' />
              <Skeleton className='h-9 w-[140px] rounded-full' />
            </div>
          </ScrollArea>
          <div className='relative p-2 bg-[#1A1B1E] rounded-lg border'>
            <Textarea
              disabled={true}
              placeholder='Start typing...'
              className='resize-none text-sm bg-[#1A1B1E] border-0 focus:ring-0 focus:outline-none focus:border-transparent pr-24 pb-8'
              rows={4}
            />
            <div className='absolute bottom-2 left-2 flex items-center gap-3'>
              <Badge
                variant='outline'
                className='px-3 h-8 text-xs sm:text-sm text-[#5C5F66]'
              >
                {sources?.length || 0} sources
              </Badge>
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <div className='flex items-center space-x-2 rounded-md cursor-pointer p-1'>
                      <span className='text-xs sm:text-sm text-[#5C5F66]'>
                        Deep search
                      </span>
                      <Switch
                        checked={false}
                        disabled={true}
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
            </div>
            <div className='absolute bottom-2 right-2'>
              <Button
                disabled={true}
                className='px-4 h-8 text-xs sm:text-sm'
              >
                Send
              </Button>
            </div>
          </div>
        </div>
      </div>
      <SourcesSidebar
        agentId={null}
        sources={sources || []}
        systemPrompt={systemPrompt || ''}
        uploadAvailable={false}
      />
    </>
  );
};

export default FuryAgentLoading;
