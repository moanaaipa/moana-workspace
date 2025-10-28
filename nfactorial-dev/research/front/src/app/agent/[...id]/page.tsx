'use client';

import { useEffect, useState } from 'react';
import { useUser, useAuth } from '@clerk/nextjs';
import { usePathname } from 'next/navigation';
import { AgentData, AgentType, getAgent } from '@/services/agents';
import { getWorkspace } from '@/services/workspace';
import FuryAgentLoading from '@/agents/fury/agent-loading';
import RecruiterAgentLoading from '@/agents/recruiter/agent-loading';
import AgentNotFound from '@/agents/common/agent-not-found';
import AgentError from '@/agents/common/agent-error';
import AgentIsPrivate from '@/agents/common/agent-is-private';
import {
  ArthurAgent,
  FuryAgent,
  TrebekAgent,
  NurlanAgent,
  RecruiterAgent,
} from '@/agents';
import { toast } from '@/hooks/use-toast';

export default function AgentRouter({ params }: { params: { id: any } }) {
  const { getToken } = useAuth();
  const { user, isLoaded: isUserLoaded } = useUser();
  const pathname = usePathname();
  const [agent, setAgent] = useState<AgentData>();
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [agentProcessing, setAgentProcessing] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState('');
  const [initialLoadingType, setInitialLoadingType] =
    useState<AgentType | null>(null);

  const agentId = params.id[0];
  const chatId = params.id[2];

  // Determine initial loading state based on URL
  useEffect(() => {
    if (pathname) {
      // Check URL patterns to determine agent type
      if (pathname.includes('/recruiter/')) {
        setInitialLoadingType(AgentType.RECRUITER);
      } else {
        setInitialLoadingType(AgentType.FURY); // Default to Fury
      }
    }
  }, [pathname]);

  const pollAgentStatus = async (id: string) => {
    const pollToken = await getToken({
      template: 'base',
      leewayInSeconds: 300,
    });
    if (!pollToken) return;
    try {
      const agent = await getAgent(id, pollToken);
      if (!agent) {
        toast({
          variant: 'destructive',
          title: 'Error',
          description: 'Failed to check agent status. Please try again later.',
        });
        setError('Failed to check agent status');
        return;
      }
      setAgent(agent);
      if (agent.status === 'ready') {
        setIsLoading(false);
        setAgentProcessing(false);
      } else {
        if (agent.creationStep) {
          setLoadingMessage(
            `${agent.creationStep} ${agent.progress?.toFixed(2)}%`
          );
        }
        setTimeout(() => pollAgentStatus(id), 4000);
      }
    } catch (error) {
      console.error('Error polling agent status:', error);
      setIsLoading(false);
      toast({
        variant: 'destructive',
        title: 'Error',
        description: 'Failed to check agent status. Please try again.',
      });
    }
  };

  useEffect(() => {
    const fetchData = async () => {
      try {
        const token = await getToken({
          leewayInSeconds: 300,
          template: 'base',
        });
        if (!token) {
          setError('Authentication token not available');
          setIsLoading(false);
          return;
        }

        if (chatId) {
          await getWorkspace(token, chatId);
        }

        const agentData = await getAgent(agentId, token);
        if (!agentData) {
          setError('AgentNotFound');
          setIsLoading(false);
          return;
        }

        setAgent(agentData);
        if (agentData.status === 'ready') {
          setIsLoading(false);
        } else {
          setAgentProcessing(true);
          pollAgentStatus(agentId);
        }
      } catch (err: any) {
        if (err.response?.status === 404) {
          setError('AgentNotFound');
        } else {
          setError(err.message || 'An unexpected error occurred');
        }
        setIsLoading(false);
      }
    };

    fetchData();
  }, []);

  if (!isUserLoaded || user == null) {
    // Use initialLoadingType for the first loading state
    return initialLoadingType === AgentType.RECRUITER ? (
      <RecruiterAgentLoading />
    ) : (
      <FuryAgentLoading />
    );
  }

  if (isLoading) {
    if (agent && agentProcessing) {
      // Once we have agent data, use its type for loading state
      switch (agent.type) {
        case AgentType.RECRUITER:
          return <RecruiterAgentLoading />;
        default:
          return (
            <FuryAgentLoading
              sources={agent.sources}
              loadingMessage={loadingMessage}
            />
          );
      }
    } else {
      // Use initialLoadingType for initial loading
      return initialLoadingType === AgentType.RECRUITER ? (
        <RecruiterAgentLoading />
      ) : (
        <FuryAgentLoading />
      );
    }
  }

  if (error === 'AgentNotFound') return <AgentNotFound />;
  if (error) return <AgentError error={error} />;

  const isOwner = agent && agent.ownerId === user.id;
  const isShareable = agent && agent.isShareable;

  if (!isOwner && !isShareable) return <AgentIsPrivate />;

  switch (agent.type) {
    case 'nurlan':
    case 'oleg':
    case 'elvira':
      return (
        <NurlanAgent
          agent={agent}
          chatId={chatId}
          user={user}
        />
      );
    case 'trebek':
      return (
        <TrebekAgent
          agent={agent}
          //@ts-ignore

          quizId={agent.quiz_id}
          user={user}
        />
      );
    case 'fury':
      return (
        <FuryAgent
          agent={agent}
          chatId={chatId}
          user={user}
        />
      );
    case 'arthur':
      return (
        <ArthurAgent
          agent={agent}
          chatId={chatId}
          user={user}
        />
      );
    case 'recruiter':
      return (
        <RecruiterAgent
          agent={agent}
          chatId={chatId}
          user={user}
        />
      );
    default:
      return <AgentError error='Invalid agent type' />;
  }
}
