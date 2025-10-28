'use client';

import {
  LeftSidebarTrigger,
  useLeftSidebar,
} from '@/components/ui/left-sidebar';
import { AlertCircleIcon } from 'lucide-react';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';

interface AgentErrorProps {
  error: string;
}

const AgentError = ({ error }: AgentErrorProps) => {
  const leftSidebar = useLeftSidebar();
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
            <div className='flex flex-row gap-2'>
              <AlertCircleIcon className='w-6 h-6 text-red-500' />
              <h1 className='text-base sm:text-lg md:text-xl font-bold'>
                Error
              </h1>
            </div>
            <p className='text-xs sm:text-sm md:text-base text-muted-foreground'>
              A problem occurred
            </p>
          </div>
        </header>
        <div className='flex-1'>
          <div className='flex flex-col items-center justify-center h-full'>
            <Alert
              variant='destructive'
              className='w-full max-w-md pl-6 text-red-500 border-2 border-red-500'
            >
              <AlertTitle className='text-md'>Error</AlertTitle>
              <AlertDescription className='text-md'>{error}</AlertDescription>
            </Alert>
          </div>
        </div>
      </div>
    </>
  );
};

export default AgentError;
