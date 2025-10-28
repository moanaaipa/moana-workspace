import React from 'react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

interface AgentItem {
  name: string;
  title: string;
  agentId: string;
  prompt: string;
  icon: string;
  files?: File[];
}

interface PopularAgentsProps {
  faqItems: AgentItem[];
  onQuerySelect: (prompt: string, agentId: string, files?: File[]) => void;
  isLoading: boolean;
}

const PopularAgents: React.FC<PopularAgentsProps> = ({
  faqItems,
  onQuerySelect,
  isLoading,
}) => {
  return (
    <div className='space-y-4 flex justify-content align-center flex-col'>
      <h2 className='text-xl font-semibold mb-4 self-center'>
        Or check out our most popular agents
      </h2>
      <div className='grid grid-cols-3 sm:grid-cols-3 md:grid-cols-3 lg:grid-cols-4 gap-2 sm:gap-4'>
        {faqItems.map((item) => (
          <TooltipProvider key={item.agentId}>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant='outline'
                  disabled={isLoading}
                  className='w-auto h-auto flex flex-col items-center justify-center p-1 sm:p-4 space-y-1 sm:space-y-2 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors text-center'
                  onClick={() =>
                    onQuerySelect(item.prompt, item.agentId, item.files)
                  }
                >
                  <span className='text-xl sm:text-3xl'>{item.icon}</span>
                  <span className='text-[10px] sm:text-sm font-medium line-clamp-2'>
                    {item.name}
                  </span>
                </Button>
              </TooltipTrigger>
              <TooltipContent>
                <Badge variant='secondary'>{item.title}</Badge>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        ))}
      </div>
    </div>
  );
};

export default PopularAgents;
