'use client';

import { useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import { createChat } from '@/services/workspace';
import { useRouter } from 'next/navigation';
import ArthurAgentLoading from '@/agents/arthur/agent-loading';

const agentId = '8f332ecd-f40d-4f06-a6a3-690c942f5a31';

const YCPage = () => {
  const router = useRouter();
  const { getToken } = useAuth();
  useEffect(() => {
    getToken({ template: 'base', leewayInSeconds: 300 }).then(async (token) => {
      if (!token) throw new Error('Authentication token is required.');
      const localChatId = await createChat(token, agentId);
      router.replace(`/agent/${agentId}/chat/${localChatId}`);
    });
  }, []);

  return <ArthurAgentLoading />;
};

export default YCPage;
