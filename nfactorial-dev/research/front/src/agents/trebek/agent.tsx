import { AgentData, AgentType } from '@/services/agents';
import { FC } from 'react';
import type { UserResource } from '@clerk/types';
import { useQuery } from '@tanstack/react-query';
import AgentHeader from '@/components/main-header';
import LeaderboardSidebar from '@/components/sidebar/leaderboard-sidebar';
import { useRightSidebar } from '@/components/ui/right-sidebar';
import { fetchLeaderboard, leaderboardKeys } from './services/use-leaderboard';
import InfiniteQuiz from './infinite-quiz';

interface TrebekAgentProps {
  agent: AgentData;
  quizId: string;
  user: UserResource;
}

const TrebekAgent: FC<TrebekAgentProps> = ({ agent, quizId, user }) => {
  // Use React Query to manage the leaderboard data
  const {
    data: leaderboardData,
    isLoading,
    error,
  } = useQuery({
    queryKey: leaderboardKeys.quiz(quizId),
    queryFn: () => fetchLeaderboard(quizId),
    refetchInterval: 5000,
    refetchOnWindowFocus: true,
    staleTime: 2000,
    retry: 3,
  });

  const { toggleSidebar } = useRightSidebar();

  return (
    <>
      <div className='flex flex-col h-screen overflow-hidden w-full'>
        <AgentHeader
          name=''
          title='Quiz'
          agentType={AgentType.TREBEK}
        />
        <div className='flex-1 overflow-y-auto bg-background'>
          <div className='w-full px-4 py-4 mx-auto lg:px-6 lg:py-6 lg:max-w-7xl'>
            <div className='space-y-2'>
              {!isLoading &&
                !error &&
                leaderboardData &&
                leaderboardData.length > 0 && (
                  <>
                    <div className='text-center px-4'>
                      Top 3:{' '}
                      {leaderboardData
                        .slice(0, 3)
                        .map((data) => data.fullname)
                        .join(', ')}
                      .
                    </div>
                    <div className='text-center'>
                      <span
                        className='text-blue-500 hover:underline cursor-pointer'
                        onClick={toggleSidebar}
                      >
                        View Leaderboard
                      </span>
                    </div>
                  </>
                )}
              <InfiniteQuiz
                quizId={quizId}
                user={user}
              />
            </div>
          </div>
        </div>
      </div>
      {!isLoading &&
        !error &&
        leaderboardData &&
        leaderboardData.length > 0 && (
          <LeaderboardSidebar leaderboardData={leaderboardData} />
        )}
    </>
  );
};

export default TrebekAgent;
