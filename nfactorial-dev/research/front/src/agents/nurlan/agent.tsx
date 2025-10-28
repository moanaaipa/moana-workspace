'use client';

import { useState, useEffect, FC } from 'react';
import { Message } from '@/components/messages/message';
import Chat from '@/components/nurlan/chat';
import TabSection from '@/components/nurlan/tab-section';
import MainHeader from '@/components/main-header';
import { UserResource } from '@clerk/types';
import { AgentData, Source, AgentType } from '@/services/agents';
import ShareAgentButton from '../common/share-agent-button';

interface DataAnalystAgentProps {
  agent: AgentData;
  chatId: string | null;
  user: UserResource;
}

const DataAnalystAgent: FC<DataAnalystAgentProps> = ({
  agent,
  chatId,
  user,
}) => {
  return (
    <div className='flex flex-col flex-grow overflow-hidden'>
      <MainHeader
        title={agent.name}
        headerLink={`/agent/${agent.id}`}
        logoUrl={agent.logoUrl}
        agentType={AgentType.OLEG}
        className='pl-16 pr-4'
        rightComponent={
          <ShareAgentButton
            agentId={agent.id}
            isShareable={agent.isShareable}
          />
        }
      />

      <div className='flex flex-col md:flex-row-reverse h-[calc(100vh-100px)] justify-center'>
        <div className={`md:h-auto h-full w-full max-w-5xl pt-4`}>
          <Chat
            agent={agent}
            chatId={chatId}
            user={user}
          />
        </div>
      </div>
    </div>
  );
};

export default DataAnalystAgent;
