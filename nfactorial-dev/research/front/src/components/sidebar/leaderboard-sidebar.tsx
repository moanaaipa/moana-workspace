import React from 'react';
import { X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import {
  RightSidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  useRightSidebar,
} from '@/components/ui/right-sidebar';
import {
  Tooltip,
  TooltipProvider,
  TooltipTrigger,
  TooltipContent,
} from '@/components/ui/tooltip';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';

export type LeaderboardEntry = {
  fullname: string;
  image_url: string;
  email: string;
  correct_count: number;
  quiz_name: string;
};

interface LeaderboardSidebarProps {
  leaderboardData: LeaderboardEntry[];
}

const LeaderboardSidebar: React.FC<LeaderboardSidebarProps> = ({
  leaderboardData,
}) => {
  const { setOpen, setOpenMobile } = useRightSidebar();
  const quizName = leaderboardData[0]?.quiz_name ?? 'Quiz';

  const getAvatarClass = (index: number): string => {
    const baseClass = 'ring-2 ring-offset-2';
    switch (index) {
      case 0:
        return `${baseClass} ring-yellow-500`; // Gold
      case 1:
        return `${baseClass} ring-gray-400`; // Silver
      case 2:
        return `${baseClass} ring-yellow-600`; // Bronze
      default:
        return '';
    }
  };

  return (
    <RightSidebar
      side='right'
      variant='floating'
    >
      <SidebarHeader>
        <div className='h-14 px-4 flex items-center justify-between'>
          <div className='font-semibold'>{quizName} Leaderboard</div>
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  variant='ghost'
                  size='icon'
                  onClick={() => {
                    setOpen(false);
                    setOpenMobile(false);
                  }}
                  className='h-8 w-8'
                >
                  <X className='h-4 w-4' />
                </Button>
              </TooltipTrigger>
              <TooltipContent>
                <p>Close Sidebar</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </div>
      </SidebarHeader>
      <SidebarContent className='w-64'>
        <SidebarGroup>
          <SidebarGroupLabel>Top Performers</SidebarGroupLabel>
          <SidebarGroupContent>
            <div className='px-2'>
              <div className='space-y-2'>
                {leaderboardData.map((entry, index) => (
                  <div
                    key={entry.email}
                    className='flex items-center justify-between p-2 rounded-lg bg-secondary/20'
                  >
                    <div className='flex items-center space-x-2'>
                      <div className='w-6 text-sm font-medium'>{index + 1}</div>
                      <Avatar className={`h-6 w-6 ${getAvatarClass(index)}`}>
                        <AvatarImage
                          src={entry.image_url}
                          alt={entry.fullname}
                        />
                        <AvatarFallback className='text-xs'>
                          {entry.fullname.charAt(0)}
                        </AvatarFallback>
                      </Avatar>
                      <span
                        className='text-sm font-medium truncate max-w-24'
                        title={entry.fullname}
                      >
                        {entry.fullname}
                      </span>
                    </div>
                    <div className='text-sm tabular-nums'>
                      {entry.correct_count}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
    </RightSidebar>
  );
};

export default LeaderboardSidebar;
