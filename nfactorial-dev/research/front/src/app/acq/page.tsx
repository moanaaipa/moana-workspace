'use client';

import { useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import { useRouter } from 'next/navigation';
import ArthurAgentLoading from '@/agents/arthur/agent-loading';

const agentId = '1d7eab4a-ca31-427c-b9c4-75f0708f2158';

const ACQPage = () => {
  const router = useRouter();
  const { getToken } = useAuth();
  useEffect(() => {
    getToken({ template: 'base', leewayInSeconds: 300 }).then(async (token) => {
      if (!token) throw new Error('Authentication token is required.');
      router.replace(`/agent/${agentId}`);
    });
  }, []);

  return <ArthurAgentLoading />;
};

export default ACQPage;
