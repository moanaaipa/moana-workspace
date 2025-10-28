import { FC } from 'react';
import { Check } from 'lucide-react';
import { SidebarMenuItem } from '@/components/ui/right-sidebar';
import { Source } from '@/services/agents';

interface SidebarMenuFileProps {
  source: Source;
}

const SidebarMenuFile: FC<SidebarMenuFileProps> = ({ source }) => {
  // Normalize progress between 0 and 100
  const normalizedProgress = Math.min(Math.max(source.progress, 0), 100);

  // Calculate the stroke-dasharray and stroke-dashoffset for the progress circle
  const circumference = 2 * Math.PI * 8; // radius = 8
  const offset = circumference - (normalizedProgress / 100) * circumference;

  const isComplete = normalizedProgress === 100;

  // Trim URL by removing https:// or http://
  const trimmedUrl =
    source.type === 'WEBFILE'
      ? source.name.replace(/^https?:\/\//, '')
      : source.name;

  return (
    <SidebarMenuItem className='flex items-center justify-between p-3 hover:bg-muted/50 rounded-lg'>
      <div className='flex flex-col flex-1 min-w-0'>
        <span className='text-sm font-medium overflow-hidden text-ellipsis whitespace-nowrap'>
          {source.type === 'WEBFILE' ? trimmedUrl : source.name}
        </span>
        <span className='text-xs text-muted-foreground'>
          {source.type === 'WEBFILE'
            ? isComplete
              ? 'Completed'
              : `${normalizedProgress}%`
            : isComplete
              ? `${source.size}`
              : `${normalizedProgress}%`}
        </span>
      </div>
      <div className='relative w-5 h-5'>
        {isComplete ? (
          <div className='absolute inset-0 flex items-center justify-center'>
            <Check className='w-4 h-4 text-green-500' />
          </div>
        ) : (
          <>
            <svg
              className='absolute w-5 h-5 transform -rotate-90'
              viewBox='0 0 20 20'
            >
              <circle
                cx='10'
                cy='10'
                r='8'
                fill='none'
                strokeWidth='2'
                className='stroke-muted/25'
              />
              <circle
                cx='10'
                cy='10'
                r='8'
                fill='none'
                strokeWidth='2'
                className={`
                  stroke-yellow-500 
                  transition-all 
                  duration-200 
                  ease-in-out
                  ${normalizedProgress < 100 ? 'animate-pulse' : ''}
                `}
                style={{
                  strokeDasharray: circumference,
                  strokeDashoffset: offset,
                  strokeLinecap: 'round',
                }}
              />
            </svg>
            {normalizedProgress < 100 && (
              <div
                className='absolute inset-0 rounded-full animate-ping opacity-75'
                style={{
                  backgroundColor: 'rgb(234 179 8 / 0.2)', // yellow-500 with low opacity
                }}
              />
            )}
          </>
        )}
      </div>
    </SidebarMenuItem>
  );
};

export default SidebarMenuFile;
