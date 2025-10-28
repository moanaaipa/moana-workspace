import { useState, FC, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { useAuth } from '@clerk/nextjs';
import ScrollableQuickActions from '@/components/scrollable-quick-actions';
import { Textarea } from '@/components/ui/textarea';
import React from 'react';
import { UserResource } from '@clerk/types';
import { AgentData, AgentType, Insight } from '@/services/agents';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import RelatedQuestions from '@/components/related-questions';
import useWebSocket from '@/hooks/use-websocket';
import useGlobalStatus from '@/hooks/use-global-status';
import { Dialog, DialogContent, DialogTrigger } from '@/components/ui/dialog';
import Plot from 'react-plotly.js';
import {
  showWelcomeToast,
  showTrialExpiredToast,
  showLimitReachedToast,
} from '../payment-toasts';
import GooglePickerComponent from '@/components/drive-google-picker';
import { useScroll } from '@/hooks/use-scroll';
import {
  AgentMessage,
  ChartMessage,
  HumanMessage,
  ImageMessage,
  LoadingAgentMessage,
  Message,
  TableMessage,
} from '../messages';
import { DBQueryMessage } from '@/components/messages/db-query-message';

interface PlanStep {
  id: number;
  description: string;
  status: 'waiting' | 'thinking' | 'complete';
  thoughts: string[];
}

interface ChatProps {
  agent: AgentData;
  chatId: string | null;
  user: UserResource;
}

const HR_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1Qmt5yGMELJF59fVFCO14zbc'
    : 'price_1QmYJoGMELJF59fV1JcSdroL';

const OLEG_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1Qx50HGMELJF59fV9kk6ePT2'
    : 'price_1QqudNGMELJF59fVwuxiwTTK';

const ELVIRA_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1QquZmGMELJF59fVOXnEFnbN'
    : 'price_1QqucdGMELJF59fVcQpSq47w';

interface ChartProps {
  content: any;
  displayModeBar: boolean;
}

const Chart: FC<ChartProps> = ({ content, displayModeBar }) => {
  let plotlyData: any = null;
  let plotlyLayout: any = null;

  try {
    const chart = typeof content === 'string' ? JSON.parse(content) : content;
    plotlyData = chart.data;
    plotlyLayout = chart.layout;
  } catch (error) {
    console.error('Failed to parse Plotly chart JSON:', error);
    return <p className='text-gray-900'>Could not render</p>;
  }

  return (
    <div className='flex h-full w-full'>
      {/* Render the Plotly chart */}
      <Plot
        data={plotlyData}
        layout={plotlyLayout}
        style={{ width: '100%', height: '100%' }}
        config={{
          responsive: true,
          displayModeBar: displayModeBar,
          displaylogo: false,
        }}
        useResizeHandler={true}
      />
    </div>
  );
};

export default function Chat({ agent, chatId, user }: ChatProps) {
  const { getToken } = useAuth();
  const [input, setInput] = useState('');
  const [insights, setInsights] = useState<Insight[]>([]);
  const [loadingInsights, setLoadingInsights] = useState(true);
  const [messages, setMessages] = useState<Message[]>([]);
  const [responseLoading, setResponseLoading] = useState(false);
  const [selectedInsight, setSelectedInsight] = useState<Insight | null>(null);
  const [currentPlan, setCurrentPlan] = useState<PlanStep[]>([]);
  const [relatedQuestions, setRelatedQuestions] = useState<string[]>([]);
  const [wrappedChatId, setWrappedChatId] = useState<string>(chatId || '');
  const scrollAreaRef = useScroll({ messages });
  const { setGlobalStatus } = useGlobalStatus(
    {
      color: 'green',
      content: 'Ready',
    },
    setResponseLoading
  );
  const textareaRef = React.useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const fetchInsights = async () => {
      try {
        if (
          agent.id === '16f2274c-43f3-4e64-b990-908fdde5de93' ||
          agent.id === 'cbbd834a-f748-4ca4-bc2e-21bb2163a5cb'
        ) {
          // Use static images for these specific agents
          const staticInsights = Array.from({ length: 9 }, (_, i) => ({
            id: `graph${i + 1}`,
            content: `/hr/graph${i + 1}.png`,
            type: 'image' as const,
          }));
          setInsights(staticInsights);
          setLoadingInsights(false);
          return;
        }

        if (agent.latestInsight) {
          setInsights([
            {
              ...agent.latestInsight,
              content:
                agent.latestInsight.type === 'image'
                  ? `data:image/png;base64,${agent.latestInsight.content}`
                  : agent.latestInsight.content,
            },
          ]);
        }
      } catch (error) {
        console.error('Error fetching insights:', error);
      } finally {
        setLoadingInsights(false);
      }
    };

    fetchInsights();
  }, [agent.id]);

  const priceId =
    agent.type === AgentType.NURLAN
      ? HR_PRICE_ID
      : agent.type === AgentType.OLEG
        ? OLEG_PRICE_ID
        : agent.type === AgentType.ELVIRA
          ? ELVIRA_PRICE_ID
          : '';

  const onWebsocketMessage = (data: any) => {
    if (data.action === 'initial') {
      if (data.object.message) {
        const regularMessages = data.object.message.filter(
          (message: any) => message.type !== 'thoughts'
        );
        const thoughts = data.object.message
          .filter((message: any) => message.type === 'thoughts')
          .map((thought: any) => {
            return {
              id: thought.id,
              description: thought.content,
              status: 'waiting',
              thoughts: [],
            };
          });
        if (regularMessages.length > 0) {
          setMessages(regularMessages);
        }
        if (thoughts.length > 0) {
          setCurrentPlan(thoughts);
        }
      }
    } else if (data.action === 'add' && data.object) {
      if (data.item === 'suggestions') {
        setRelatedQuestions(data.object);
      }
      if (data.item === 'message') {
        if (data.object.type === 'thoughts') {
          setCurrentPlan((prevPlans) => {
            const existingMessage = prevPlans.find(
              (msg) => msg.id === data.object.id
            );
            if (existingMessage) return prevPlans;
            return [
              ...prevPlans,
              {
                id: data.object.id,
                description: data.object.content,
                status: 'waiting',
                thoughts: [],
              },
            ];
          });
        } else {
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
      }
    } else if (data.action === 'update' && data.object) {
      setGlobalStatus({
        color: data.object.color,
        content: data.object.desc,
      });
    }
  };

  useWebSocket(onWebsocketMessage, wrappedChatId);

  const handleSubmit = async (prompt?: string) => {
    const messageText = prompt || input;
    if (messageText.trim() === '' || responseLoading || !agent?.id) return;

    try {
      setResponseLoading(true);

      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) {
        toast({
          title:
            agent.language === 'ru'
              ? 'Ошибка авторизации'
              : 'Authorization Error',
          description:
            agent.language === 'ru'
              ? 'Пожалуйста, обновите страницу и попробуйте снова.'
              : 'Please refresh the page and try again.',
        });
        setResponseLoading(false);
        return;
      }

      setMessages((prevMessages) => [
        ...prevMessages,
        { author: 'You', content: messageText, type: 'text' },
      ]);
      setInput('');
      setRelatedQuestions([]);

      const res = await backendApiInstance.post(
        '/api/message/',
        {
          prompt: messageText,
          workspace_id: wrappedChatId || '',
          agent_id: agent.id,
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
    } catch (error: any) {
      console.error('Error sending message:', error);
      setResponseLoading(false);

      if (error.response?.status === 402) {
        const errorData = error.response.data.detail;
        if (errorData.trial_required) {
          showWelcomeToast(priceId, agent.language ? 'ru' : 'en');
        } else if (errorData.trial_expired) {
          showTrialExpiredToast(priceId, agent.language ? 'ru' : 'en');
        } else if (errorData.limit_reached) {
          showLimitReachedToast(priceId, agent.language ? 'ru' : 'en');
        } else {
          toast({
            title: agent.language ? 'Ошибка' : 'Error',
            description: `${error.response.data.detail.message}`,
            variant: 'destructive',
          });
        }
      } else {
        toast({
          title: 'Error',
          variant: 'destructive',
          description:
            error.response?.data?.detail?.message ||
            error.response?.data?.detail ||
            error.message,
          duration: 5000,
        });
      }
    }
  };

  const handleSubmitForm = async (e: React.FormEvent) => {
    e.preventDefault();
    handleSubmit();
  };

  const submitPrompt = async (prompt: string) => {
    handleSubmit(prompt);
  };

  return (
    <Dialog
      open={!!selectedInsight}
      onOpenChange={(open) => {
        if (!open) setSelectedInsight(null);
      }}
    >
      <div className='flex flex-col h-full'>
        {messages.length > 0 ? (
          <ScrollArea
            className='flex-grow p-4'
            ref={scrollAreaRef}
          >
            {messages.map((message, idx) => {
              if (message.author === 'Assistant') {
                const commonProps = {
                  idx,
                  language: agent.language,
                  messageId: message.id,
                };

                switch (message.type) {
                  case 'image':
                    return (
                      <ImageMessage
                        content={message.content}
                        {...commonProps}
                      />
                    );

                  case 'chart':
                    return (
                      <ChartMessage
                        content={message.content}
                        {...commonProps}
                      />
                    );

                  case 'export-file':
                    return (
                      <TableMessage
                        content={message.content}
                        {...commonProps}
                      />
                    );

                  case 'db-query':
                    return (
                      <DBQueryMessage
                        content={message.content}
                        {...commonProps}
                      />
                    );

                  default: // 'text' or any other type
                    return (
                      <AgentMessage
                        content={message.content}
                        {...commonProps}
                      />
                    );
                }
              } else {
                // Human message
                return (
                  <HumanMessage
                    key={idx}
                    content={message.content}
                    avatar={user?.imageUrl}
                    name={user?.fullName}
                  />
                );
              }
            })}

            {relatedQuestions.length > 0 && (
              <RelatedQuestions
                questions={relatedQuestions}
                onQuestionSelect={(related) => {
                  submitPrompt(related);
                }}
              />
            )}

            {responseLoading && currentPlan && (
              <LoadingAgentMessage
                loadingMessage={
                  currentPlan
                    .filter(
                      (step) =>
                        step.status === 'thinking' || step.status === 'waiting'
                    )
                    .slice(-1)[0]?.description ||
                  (agent.language === 'ru' ? 'Думаю' : 'Thinking')
                }
                status='thinking'
              />
            )}
          </ScrollArea>
        ) : (
          <div className='relative md:overflow-hidden overflow-auto flex-grow lg:p-0 p-4'>
            {loadingInsights || insights.length === 0 ? (
              <div className='flex flex-col items-center justify-center h-full gap-4'>
                <p className='text-sm text-gray-500'>
                  {agent.language === 'ru'
                    ? 'Инсайты появятся здесь, когда будут готовы'
                    : 'Insights will appear here once ready'}
                </p>
              </div>
            ) : (
              <div
                className={`w-full h-full grid md:grid-cols-${Math.min(3, insights.length)} md:grid-rows-${Math.ceil(insights.length / 3)} grid-cols-1 gap-1`}
              >
                {insights.map(
                  (insight, index) =>
                    insight.content && (
                      <DialogTrigger
                        asChild
                        key={insight.id}
                      >
                        <div
                          key={insight.id}
                          onClick={() => {
                            setSelectedInsight(insight);
                          }}
                          className='md:h-full h-48 flex items-center justify-center bg-white p-1 rounded-sm cursor-pointer overflow-hidden'
                        >
                          {insight.type === 'chart' ? (
                            <Chart
                              content={insight.content}
                              displayModeBar={false}
                            />
                          ) : (
                            <img
                              src={insight.content}
                              alt={`Insight ${index + 1}`}
                              className='flex h-full w-full object-contain'
                            />
                          )}
                        </div>
                      </DialogTrigger>
                    )
                )}
              </div>
            )}
          </div>
        )}

        <form
          onSubmit={handleSubmitForm}
          className='p-4'
        >
          {messages.length === 0 && (
            <ScrollableQuickActions
              language={agent.language}
              quickActions={agent.quickActions}
              onActionClick={(actionPrompt) => {
                submitPrompt(actionPrompt);
              }}
            />
          )}
          <div className='relative p-2 bg-background rounded-lg border'>
            <Textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSubmit();
                }
              }}
              placeholder={
                agent.language === 'ru' ? 'Написать Akio' : 'Message Akio'
              }
              className='resize-none text-sm bg-background border-0 focus:ring-0 focus:outline-none focus:border-transparent pr-32 pb-8 min-h-[80px] max-h-[300px] overflow-y-auto'
            />
            <div className='absolute bottom-4 right-4'>
              {/*<GooglePickerComponent agentId={agent.id} />*/}
              <Button
                onClick={() => {
                  handleSubmit();
                }}
                disabled={responseLoading}
                className='px-4 h-8 text-xs sm:text-sm'
              >
                {responseLoading
                  ? agent.language === 'ru'
                    ? 'Отправка...'
                    : 'Sending...'
                  : agent.language === 'ru'
                    ? 'Отправить'
                    : 'Send'}
              </Button>
            </div>
          </div>
        </form>

        <DialogContent className='max-w-5xl h-full'>
          {selectedInsight && (
            <div className='relative overflow-hidden flex-grow bg-white m-4 rounded-lg p-4'>
              {selectedInsight.type === 'chart' ? (
                <Chart
                  content={selectedInsight.content}
                  displayModeBar={true}
                />
              ) : (
                <img
                  src={selectedInsight.content}
                  alt={`Image`}
                  className='h-full w-full object-contain'
                />
              )}
            </div>
          )}
        </DialogContent>
      </div>
    </Dialog>
  );
}
