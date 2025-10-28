import React from 'react';
import { CircleDot, CheckCircle2 } from 'lucide-react';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

interface StatusIndicatorProps {
  status: 'extracted' | 'evaluated';
  className?: string;
}

const StatusCell: React.FC<StatusIndicatorProps> = ({ status, className }) => {
  const getStatusDetails = () => {
    switch (status) {
      case 'extracted':
        return {
          icon: <CircleDot className='h-4 w-4 text-blue-500 animate-pulse' />,
          text: 'Извлечен',
          description: 'Information has been extracted, pending evaluation',
        };
      case 'evaluated':
        return {
          icon: <CheckCircle2 className='h-4 w-4 text-green-500' />,
          text: 'Оценен',
          description: 'Candidate has been fully evaluated',
        };
      default:
        return {
          icon: <CircleDot className='h-4 w-4 text-gray-500' />,
          text: 'Unknown',
          description: 'Status unknown',
        };
    }
  };

  const details = getStatusDetails();

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger className='cursor-default'>
          <div className='flex items-center gap-2'>
            {details.icon}
            <span className='text-sm font-medium'>{details.text}</span>
          </div>
        </TooltipTrigger>
        <TooltipContent>
          <p>{details.description}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
};

export default StatusCell;
