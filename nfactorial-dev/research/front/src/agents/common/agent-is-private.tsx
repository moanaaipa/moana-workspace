'use client';

import {
  LeftSidebarTrigger,
  useLeftSidebar,
} from '@/components/ui/left-sidebar';
import { LockIcon } from 'lucide-react';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
const AgentIsPrivate = () => {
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
              <LockIcon className='w-6 h-6 text-red-500' />
              <h1 className='text-base sm:text-lg md:text-xl font-bold'>
                Access restricted
              </h1>
            </div>
            <p className='text-xs sm:text-sm md:text-base text-muted-foreground'>
              This agent is private
            </p>
          </div>
        </header>
        <div className='flex-1'>
          <div className='flex flex-col items-center justify-center h-full'>
            <Alert className='w-full max-w-md bg-secondary pl-6 text-red-500 border-2 border-red-500'>
              <AlertTitle className='text-md'>Access Denied</AlertTitle>
              <AlertDescription className='text-md'>
                This agent is not shareable. Please ask the owner to make it
                shareable.
              </AlertDescription>
            </Alert>
          </div>
        </div>
      </div>
    </>
  );
};

export default AgentIsPrivate;
