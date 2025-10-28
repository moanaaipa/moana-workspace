'use client';
import React, { FC, useRef, useState } from 'react';
import Header from '@/components/main-header';
import SourcesSidebar from '@/components/sidebar/sources-sidebar';
import { ChatTextarea } from '@/components/chat-textarea';
import { toast } from '@/hooks/use-toast';
import { AgentData, Source } from '@/services/agents';
import { useAuth } from '@clerk/nextjs';
import backendApiInstance from '@/services';
import { useDeepSearch } from '@/hooks/use-deep-search';
import { UserResource } from '@clerk/types';
import useGlobalStatus from '@/hooks/use-global-status';
import useLoadingMessage from '@/hooks/use-loading-message';
import useWebSocket from '@/hooks/use-websocket';
import {
  AgentMessage,
  HumanMessage,
  Message,
} from '@/components/messages/message';
import RelatedQuestions from '@/components/related-questions';
import ScrollableQuickActions from '@/components/scrollable-quick-actions';
import { LoadingAgentMessage } from '@/components/messages';
interface AgentChatProps {
  agent: AgentData;
  chatId: string | null;
  user: UserResource;
}

const AgentChat: FC<AgentChatProps> = ({ agent, chatId, user }) => {
  const [message, setMessage] = useState('');
  const [isMessageSending, setIsMessageSending] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [relatedQuestions, setRelatedQuestions] = useState<string[]>([]);
  const [responseLoading, setResponseLoading] = useState(false);
  const [sources, setSources] = useState<Source[]>(agent.sources);
  const [wrappedChatId, setWrappedChatId] = useState<string>(chatId || '');

  const { getToken } = useAuth();
  const { isDeepSearch, toggleDeepSearch } = useDeepSearch(agent.type);
  const { setGlobalStatus } = useGlobalStatus(
    {
      color: 'green',
      content: 'Ready',
    },
    setResponseLoading
  );

  const loadingMessage = useLoadingMessage(agent.loadingMessages);

  const onWebsocketMessage = (data: any) => {
    if (data.action === 'initial') {
      if (data.object.message) {
        setMessages(data.object.message);
      }
      if (data.object.files) {
        setSources(data.object.files);
      }
      if (data.object.workspace) {
        setGlobalStatus({
          color: data.object.workspace.color,
          content: data.object.workspace.desc,
        });
      }
    } else if (data.action === 'add' && data.object) {
      if (data.item === 'message') {
        setMessages((prevMessages) => {
          const existingMessage = prevMessages.find(
            (msg) => msg.id === data.object.id
          );
          if (existingMessage) return prevMessages;
          return [
            ...prevMessages,
            {
              ...data.object,
              type: data.object.type || 'text',
            },
          ];
        });
      }
      if (data.item === 'suggestions') {
        setRelatedQuestions(data.object);
      }
    } else if (data.action === 'update' && data.object) {
      if (data.item === 'workspace') {
        setGlobalStatus({
          color: data.object.color,
          content: data.object.desc,
        });
      }
      if (data.item === 'message') {
        setSources((prevSources) => {
          const existingSource = prevSources.find(
            (source) => source.id === data.object.id
          );
          if (existingSource) {
            return prevSources.map((source) =>
              source.id === data.object.id
                ? {
                    ...source,
                    name: data.object.name,
                    progress: data.object.progress,
                    size: data.object.size,
                    type: data.object.type,
                  }
                : source
            );
          } else {
            return [
              ...prevSources,
              {
                id: data.object.id,
                name: data.object.name,
                progress: data.object.progress,
                size: data.object.size,
                type: data.object.type,
              },
            ];
          }
        });
      }
    }
  };

  useWebSocket(onWebsocketMessage, wrappedChatId);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const resetChat = () => {
    setIsMessageSending(false);
    setResponseLoading(false);
    setMessage('');
  };

  const handleSendMessage = async () => {
    if (message.trim() === '' || !agent?.id) return;
    try {
      setIsMessageSending(true);
      setResponseLoading(true);

      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) {
        toast({
          title: 'Authorization error',
          description: 'Please refresh the page and try again.',
        });
        resetChat();
        return;
      }

      const newMessage: Message = {
        author: 'You',
        content: message,
        type: 'text',
      };

      setMessages((prevMessages) => [...prevMessages, newMessage]);
      setMessage('');
      setRelatedQuestions([]);

      const res = await backendApiInstance.post(
        '/api/message/',
        {
          prompt: message,
          workspace_id: wrappedChatId || '',
          agent_id: agent.id,
          deep_search: isDeepSearch,
        },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      const newChatId = res.data.workspace_id;
      if (newChatId && newChatId !== chatId) {
        const newUrl = `/agent/${agent.id}/chat/${newChatId}`;
        window.history.replaceState(
          { ...window.history.state, as: newUrl, url: newUrl },
          '',
          newUrl
        );
        setWrappedChatId(newChatId);
      }
      setIsMessageSending(false);
    } catch (error: any) {
      console.error('Error sending message:', error);
      toast({
        title: 'An error occurred',
        description:
          error.response?.data?.detail?.message ||
          error.response?.data?.detail ||
          error.message,
      });
      resetChat();
    }
  };

  return (
    <>
      <div className='flex flex-col h-screen overflow-hidden w-full'>
        {/* Header Section */}
        <Header
          name={agent.name}
          title={agent.title}
        />

        {/* Messages Section */}
        <div className='flex-1 overflow-y-auto bg-background'>
          <div className='w-full px-4 py-4 mx-auto lg:px-6 lg:py-6 lg:max-w-7xl'>
            <div className='space-y-4'>
              {messages.length > 0 ? (
                messages.map((message, index) =>
                  message.author === 'Assistant' ? (
                    <AgentMessage
                      content={message.content}
                      key={index}
                    />
                  ) : (
                    <HumanMessage
                      content={message.content}
                      key={index}
                      avatar={user.imageUrl}
                      name={user.fullName}
                    />
                  )
                )
              ) : (
                <p className='text-center text-muted-foreground mt-4'>
                  No messages yet. Start a conversation!
                </p>
              )}

              {relatedQuestions.length > 0 && (
                <RelatedQuestions
                  questions={relatedQuestions}
                  onQuestionSelect={(related) => setMessage(related)}
                />
              )}

              {responseLoading && (
                <LoadingAgentMessage loadingMessage={loadingMessage} />
              )}

              {/* Ensure scroll-to-bottom reference is preserved */}
              <div ref={messagesEndRef} />
            </div>
          </div>
        </div>
        {/* Chat Input Section */}
        <div className='p-4 bg-background border-t border-muted lg:px-6 lg:py-6'>
          {messages.length === 0 && (
            <ScrollableQuickActions
              quickActions={agent.quickActions || []}
              onActionClick={(actionPrompt) => {
                setMessage(actionPrompt);
              }}
            />
          )}
          <ChatTextarea
            chatReady={agent.status === 'ready'}
            sourcesCount={sources.length || 0}
            inputMessage={message}
            setInputMessage={setMessage}
            isMessageSending={isMessageSending}
            handleSendMessage={handleSendMessage}
            isDeepSearch={isDeepSearch}
            setIsDeepSearch={toggleDeepSearch}
            agentId={agent.id}
            agentType={agent.type}
          />
        </div>
      </div>

      {/* Sources Sidebar */}
      <SourcesSidebar
        uploadAvailable={true}
        agentId={agent.id}
        sources={sources || []}
        systemPrompt={agent.systemPrompt || ''}
      />
    </>
  );
};

export default AgentChat;
