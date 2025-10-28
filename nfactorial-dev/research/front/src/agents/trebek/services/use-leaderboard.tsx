import { LeaderboardEntry } from '@/components/sidebar/leaderboard-sidebar';
import backendApiInstance from '@/services';
import { useQuery } from '@tanstack/react-query';

export const leaderboardKeys = {
  all: ['leaderboard'] as const,
  quiz: (quizId: string) => [...leaderboardKeys.all, quizId] as const,
};

export const fetchLeaderboard = async (
  quizId: string
): Promise<LeaderboardEntry[]> => {
  const response = await backendApiInstance.get(
    `/api/quiz/${quizId}/leaderboard`
  );
  if (response.status !== 200) {
    throw new Error('Failed to fetch leaderboard data');
  }
  return response.data;
};

export const useLeaderboard = (quizId: string) => {
  return useQuery({
    queryKey: leaderboardKeys.quiz(quizId),
    queryFn: () => fetchLeaderboard(quizId),
    refetchInterval: 5000,
    refetchOnWindowFocus: true,
    staleTime: 2000,
    retry: 3,
  });
};
