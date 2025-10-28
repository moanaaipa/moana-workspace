'use client';
import React, { FC, useRef, useState } from 'react';
import Header from '@/components/main-header';
import { ChatTextarea } from '@/components/chat-textarea';
import { toast } from '@/hooks/use-toast';
import { AgentData, AgentType, Source } from '@/services/agents';
import { useAuth } from '@clerk/nextjs';
import { useRouter } from 'next/navigation';
import backendApiInstance from '@/services';
import { useDeepSearch } from '@/hooks/use-deep-search';
import type { UserResource } from '@clerk/types';
import { MessageCircle } from 'lucide-react';
import useWebSocket from '@/hooks/use-websocket';
import useGlobalStatus from '@/hooks/use-global-status';
import useLoadingMessage from '@/hooks/use-loading-message';
import { useLeftSidebar } from '@/components/ui/left-sidebar';
import {
  AgentMessage,
  HumanMessage,
  Message,
} from '@/components/messages/message';
import RelatedQuestions from '@/components/related-questions';
import ScrollableQuickActions from '@/components/scrollable-quick-actions';
import SchemaEditor from '@/agents/arthur/schema-editor';
import UploadFormDialog from '@/components/upload-form-dialog';
import EditColumnsDialog from '@/agents/arthur/edit-columns-dialog';
import { DownloadTableButton } from '@/agents/arthur/download-table-button';
import FilteredSourcesHeader from '@/agents/arthur/filtered-sources-header';
import DataTable, { FilterValue } from '@/agents/arthur/data-table';
import { LoadingAgentMessage } from '@/components/messages';

interface ArthurAgentProps {
  agent: AgentData;
  chatId?: string;
  user: UserResource;
}

const ArthurAgent: FC<ArthurAgentProps> = ({ agent, chatId, user }) => {
  const router = useRouter();
  const [message, setMessage] = useState('');
  const { getToken } = useAuth();
  const [isMessageSending, setIsMessageSending] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [relatedQuestions, setRelatedQuestions] = useState<string[]>([]);
  const [responseLoading, setResponseLoading] = useState(false);
  const { isDeepSearch, toggleDeepSearch } = useDeepSearch(agent.type);
  const { setGlobalStatus } = useGlobalStatus(
    {
      color: 'green',
      content: 'Ready',
    },
    setResponseLoading
  );
  const loadingMessage = useLoadingMessage(agent.loadingMessages || []);

  const [sources, setSources] = useState<Source[]>(agent.sources || []);

  const [filters, setFilters] = useState<Record<string, any[]>>({});

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [filteredCount, setFilteredCount] = useState<number>(0);
  const hasActiveFilters = Object.values(filters).some(
    (filterArray) => filterArray.length > 0
  );
  const [tableData, setTableData] = useState<Record<string, any>[]>([]);
  const [tableSettings, setTableSettings] = useState<Record<string, any>>({});

  // Handle incoming data from WebSocket
  const onWebsocketData = (data: any) => {
    switch (data.action) {
      case 'initial':
        handleInitialData(data.object);
        break;
      case 'add':
        handleAddData(data.item, data.object);
        break;
      case 'update':
        handleUpdateData(data.item, data.object);
        break;
      case 'delete':
        handleDeleteData(data.item, data.object);
        break;
      default:
        break;
    }
  };

  const handleInitialData = (object: any) => {
    if (object.message) setMessages(object.message);
    if (object.table && Array.isArray(object.table)) {
      setTableData(object.table);
    } else {
      setTableData([]);
    }
    if (object.table_settings) setTableSettings(object.table_settings);
    if (object.files) setSources(object.files);
    if (object.workspace) {
      setGlobalStatus({
        color: object.workspace.color,
        content: object.workspace.desc,
      });
    }
  };

  const handleAddData = (item: string, object: any) => {
    if (!object) return;
    if (item === 'message') {
      setMessages((prevMessages) => {
        const existingMessage = prevMessages.find(
          (msg) => msg.id === object.id
        );
        if (existingMessage) return prevMessages;
        return [
          ...prevMessages,
          {
            ...object,
            type: object.type || 'text',
          },
        ];
      });
    }
    if (item === 'suggestions') setRelatedQuestions(object);
  };

  const handleUpdateData = (item: string, object: any) => {
    if (!object) return;
    if (item === 'workspace') {
      setGlobalStatus({
        color: object.color,
        content: object.desc,
      });
    }
    if (item === 'cell') {
      setTableData((prevTableData: any) => {
        const updatedTableData = prevTableData.map(
          (row: Record<string, any>) => {
            if (row.source_id === object.file_id) {
              const newRow = { ...row };
              newRow[object.field] = object.value;
              return newRow;
            }
            return row;
          }
        );
        return updatedTableData;
      });
      setTableSettings((prevTableSettings: any) => {
        prevTableSettings['widths'][object.field] = Math.max(
          object.width,
          prevTableSettings['widths'][object.field]
        );
        return prevTableSettings;
      });
    }
    if (item === 'filters') {
      const serverFilterTypeMap: Record<string, FilterValue['type']> = {
        includes: 'contains',
        equals: 'equals',
        startsWith: 'startsWith',
        endsWith: 'endsWith',
        greaterThan: 'greaterThan',
        lessThan: 'lessThan',
      };
      const updatedFilters = object.reduce(
        (acc: Record<string, FilterValue[]>, filter: any) => {
          acc[filter.column_name] = (filter.filters || []).map((f: any) => ({
            type: serverFilterTypeMap[f.filterName] || 'equals',
            value: f.value,
          }));
          return acc;
        },
        {}
      );

      setFilters(updatedFilters);
    }
    if (item === 'message') {
      setSources((prevSources) => {
        const existingSource = prevSources.find(
          (source) => source.id === object.id
        );
        if (existingSource) {
          return prevSources.map((source) =>
            source.id === object.id
              ? {
                  ...source,
                  name: object.name,
                  progress: object.progress,
                  size: object.size,
                  type: object.type,
                }
              : source
          );
        } else {
          return [
            ...prevSources,
            {
              id: object.id,
              name: object.name,
              progress: object.progress,
              size: object.size,
              type: object.type,
            },
          ];
        }
      });
      setTableData((prevTableData: any) => {
        const existingSource = prevTableData.find(
          (row: any) => row.source_id === object.id
        );
        if (existingSource) return prevTableData;
        return [
          ...prevTableData,
          {
            source_id: object.id,
            source_type: object.type,
          },
        ];
      });
    }
  };

  const handleDeleteData = (item: string, object: any) => {
    if (item === 'cell') {
      setTableData((prevTableData) => {
        const updatedTableData = prevTableData.map((row) => {
          if (row.id === object.file_id) {
            const newRow = { ...row };
            delete newRow[object.field];
            return newRow;
          }
          return row;
        });
        return updatedTableData;
      });
    }
  };

  useWebSocket(onWebsocketData, chatId);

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
          workspace_id: chatId || '',
          agent_id: agent.id,
          deep_search: isDeepSearch,
        },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      const newChatId = res.data.workspace_id;
      if (newChatId && newChatId !== chatId) {
        router.replace(`/agent/${agent.id}/chat/${newChatId}`);
      } else {
        setIsMessageSending(false);
      }
    } catch (error: any) {
      console.error('Error sending message:', error);
      toast({
        title: 'An error occurred',
        description:
          error.response?.data?.detail?.message ||
          error.response?.data?.detail ||
          error.message,
        variant: 'destructive',
      });
      resetChat();
    }
  };

  if (!chatId) {
    return (
      <>
        <div className='flex flex-col h-screen overflow-hidden w-full'>
          <Header
            name=''
            title='Confirm table columns'
            agentType={AgentType.ARTHUR}
          />
          <div className='flex-1 overflow-y-auto bg-background'>
            <div className='w-full px-4 py-4 mx-auto lg:px-6 lg:py-6 lg:max-w-7xl'>
              <div className='space-y-4'>
                <SchemaEditor
                  agentId={agent.id}
                  initialSchema={agent.schema}
                  chatId={null}
                />
              </div>
            </div>
          </div>
        </div>
        {/* <SourcesSidebar
          agentId={agent.id}
          sources={sources || []}
          systemPrompt={agent.systemPrompt || ''}
          uploadAvailable={false}
        /> */}
      </>
    );
  }

  const canEditTable = !(agent.isShareable ?? false);

  return (
    <>
      {/* Data table section */}
      <div className='w-[70%] border-r border-border flex flex-col h-screen overflow-hidden'>
        {/* Fixed header */}
        <div className='border-b border-border p-4 flex justify-between items-center h-16'>
          <FilteredSourcesHeader
            totalSources={sources.length}
            filteredSources={filteredCount}
            hasActiveFilters={hasActiveFilters}
          />
          <div className='w-70 flex flex-row gap-3'>
            {canEditTable && <UploadFormDialog agentId={agent.id} />}
            {canEditTable && (
              <EditColumnsDialog
                agentId={agent.id}
                agentSchema={agent.schema}
                chatId={chatId}
              />
            )}
            <DownloadTableButton
              tableData={tableData}
              tableSettings={tableSettings}
              sources={sources}
            />
          </div>
        </div>
        <div className='flex-1 overflow-y-auto'>
          <DataTable
            tableData={tableData}
            tableSettings={tableSettings}
            sources={sources}
            filters={filters}
            setFilters={setFilters}
            onFilteredCountChange={(filtered) => setFilteredCount(filtered)}
          />
        </div>
      </div>

      {/* Chat Section */}
      <div className='w-[30%] flex flex-col h-screen overflow-hidden'>
        {/* Fixed Header */}
        <div className='border-b border-border p-4 flex-shrink-0 h-16'>
          <h2 className='text-lg font-semibold flex items-center gap-2'>
            <MessageCircle className='w-5 h-5' />
            Chat with {agent.name}
          </h2>
        </div>

        {/* Scrollable Messages Section */}
        <div className='flex-1 overflow-y-auto bg-background'>
          <div className='w-full px-4 py-4 mx-auto lg:px-6 lg:py-6'>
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
                      avatar={user?.imageUrl}
                      name={user?.fullName}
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

              <div ref={messagesEndRef} />
            </div>
          </div>
        </div>

        {/* Fixed Bottom Section */}
        <div className='border-t border-muted bg-background p-4 flex-shrink-0 lg:px-6 lg:py-6'>
          {messages.length === 0 && (
            <ScrollableQuickActions
              quickActions={agent?.quickActions || []}
              onActionClick={(actionPrompt) => {
                setMessage(actionPrompt);
              }}
            />
          )}
          {agent && (
            <ChatTextarea
              chatReady={agent.status === 'ready'}
              sourcesCount={agent.sources.length || 0}
              inputMessage={message}
              setInputMessage={setMessage}
              isMessageSending={isMessageSending}
              handleSendMessage={handleSendMessage}
              isDeepSearch={isDeepSearch}
              setIsDeepSearch={toggleDeepSearch}
              agentId={agent.id}
              agentType={AgentType.ARTHUR}
            />
          )}
        </div>
      </div>
    </>
  );
};

export default React.memo(ArthurAgent);
