'use client';

import ArthurAgentLoading from '@/agents/arthur/agent-loading';
import { createChat } from '@/services/workspace';
import { useAuth } from '@clerk/nextjs';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';

const agentId =
  process.env.NODE_ENV === 'production'
    ? 'a9ce058d-2240-42e4-9e74-6f41a01aebed'
    : '8dbb09ba-bf83-41ea-aaa0-f5ccb0850d65';

const SP500Page = () => {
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

export default SP500Page;
