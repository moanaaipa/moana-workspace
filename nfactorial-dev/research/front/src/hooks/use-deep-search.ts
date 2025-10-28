import { useState, useEffect } from 'react';
import { toast } from '@/hooks/use-toast';
import { useRouter } from 'next/navigation';
import { useAuth } from '@clerk/nextjs';
import useLocalStorage from './use-local-storage';
import { AgentType } from '@/services/agents';
import { getSubscriptionStatus } from '@/services/subscriptions';

export const useDeepSearch = (agentType: AgentType) => {
  const [isDeepSearch, setIsDeepSearch] = useLocalStorage(
    'isDeepSearch',
    false
  );
  const [usageData, setUsageData] = useState<any>(null);
  const router = useRouter();
  const { getToken } = useAuth();

  const fetchUsageData = async () => {
    const token = await getToken({ template: 'base', leewayInSeconds: 300 });
    if (token) {
      try {
        const data = await getSubscriptionStatus(token);
        setUsageData(data);
        return data;
      } catch (error) {
        console.error('Error fetching subscription status:', error);
        toast({
          title: 'Error',
          description: 'Failed to fetch subscription status.',
        });
        return null;
      }
    }
    return null;
  };

  const toggleDeepSearch = async () => {
    if (agentType === AgentType.ARTHUR) {
      setIsDeepSearch(true);
      return;
    }

    const currentUsage = usageData || (await fetchUsageData());
    const deepSearchAgent = currentUsage?.agents.find(
      (agent: any) => agent.agentType === 'q/a'
    );

    if (!deepSearchAgent) {
      toast({
        title: 'Error',
        description: 'No usage data found for this agent.',
      });
      return;
    }

    const deepSearchLeft =
      deepSearchAgent.limits.deepSearchLimit -
      deepSearchAgent.usage.deepSearchUsed;

    if (!isDeepSearch && deepSearchLeft <= 0) {
      toast({
        title: 'Deep Search Limit Reached',
        description: 'You have reached the limit for Deep Search usage.',
      });
      setIsDeepSearch(false); // Ensure Deep Search is turned off
      router.push('/pricing');
    } else {
      setIsDeepSearch(!isDeepSearch);
    }
  };

  useEffect(() => {
    fetchUsageData();
  }, []);

  return { isDeepSearch, toggleDeepSearch, usageData };
};
