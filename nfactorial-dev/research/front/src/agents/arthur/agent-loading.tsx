import React from 'react';

const ArthurAgentLoading = () => {
  return (
    <>
      {/* Data table section (70%) */}
      <div className='w-[70%] border-r border-border flex flex-col h-screen overflow-hidden'>
        {/* Fixed header */}
        <div className='border-b border-border p-4 flex justify-between items-center h-16'>
          <div className='flex items-center gap-2'>
            <div className='h-4 w-24 bg-muted animate-pulse rounded' />
            <div className='h-4 w-16 bg-muted animate-pulse rounded' />
          </div>
          <div className='flex gap-3'>
            <div className='h-8 w-24 bg-muted animate-pulse rounded' />
            <div className='h-8 w-24 bg-muted animate-pulse rounded' />
            <div className='h-8 w-24 bg-muted animate-pulse rounded' />
          </div>
        </div>

        {/* Table loading state */}
        <div className='flex-1 overflow-y-auto p-4'>
          {/* Table header */}
          <div className='grid grid-cols-4 gap-4 mb-4'>
            {[...Array(4)].map((_, i) => (
              <div
                key={`header-${i}`}
                className='h-8 bg-muted animate-pulse rounded'
              />
            ))}
          </div>

          {/* Table rows */}
          {[...Array(8)].map((_, rowIndex) => (
            <div
              key={`row-${rowIndex}`}
              className='grid grid-cols-4 gap-4 mb-4'
            >
              {[...Array(4)].map((_, colIndex) => (
                <div
                  key={`cell-${rowIndex}-${colIndex}`}
                  className='h-12 bg-muted animate-pulse rounded'
                />
              ))}
            </div>
          ))}
        </div>
      </div>

      {/* Chat Section (30%) */}
      <div className='w-[30%] flex flex-col h-screen overflow-hidden'>
        {/* Fixed Header */}
        <div className='border-b border-border p-4 flex-shrink-0 h-16'>
          <div className='flex items-center gap-2'>
            <div className='h-5 w-5 bg-muted animate-pulse rounded' />
            <div className='h-6 w-48 bg-muted animate-pulse rounded' />
          </div>
        </div>

        {/* Messages Section */}
        <div className='flex-1 overflow-y-auto bg-background p-4'>
          <div className='space-y-4'>
            {/* Loading message bubbles */}
            {[...Array(4)].map((_, i) => (
              <div
                key={`message-${i}`}
                className='flex flex-col gap-2'
              >
                <div className='flex items-center gap-2 mb-1'>
                  <div className='h-8 w-8 bg-muted animate-pulse rounded-full' />
                  <div className='h-4 w-24 bg-muted animate-pulse rounded' />
                </div>
                <div className='h-16 w-4/5 bg-muted animate-pulse rounded' />
              </div>
            ))}
          </div>
        </div>

        {/* Chat Input Area */}
        <div className='border-t border-muted bg-background p-4 lg:px-6 lg:py-6'>
          {/* Quick actions skeleton */}
          <div className='flex gap-2 mb-4 overflow-x-auto'>
            {[...Array(3)].map((_, i) => (
              <div
                key={`action-${i}`}
                className='h-8 w-32 flex-shrink-0 bg-muted animate-pulse rounded'
              />
            ))}
          </div>

          {/* Input area skeleton */}
          <div className='relative'>
            <div className='h-24 w-full bg-muted animate-pulse rounded' />
            <div className='absolute bottom-2 right-2 h-8 w-24 bg-muted/50 animate-pulse rounded' />
          </div>
        </div>
      </div>
    </>
  );
};

export default ArthurAgentLoading;
