'use client';
import React from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { CheckCheckIcon } from 'lucide-react';

const Status = () => {
  return (
    <div className='min-h-screen bg-zinc-950 flex items-center justify-center p-4'>
      <Card className='w-full max-w-md bg-zinc-950 border-zinc-800'>
        <CardContent className='flex flex-col items-center justify-center space-y-6 pt-6'>
          <div className='rounded-full bg-zinc-900 p-3'>
            <CheckCheckIcon className='w-6 h-6 text-primary' />
          </div>

          <div className='text-center space-y-2'>
            <h2 className='text-2xl font-semibold text-white'>
              Ping successful
            </h2>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default Status;
