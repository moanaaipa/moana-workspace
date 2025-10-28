import React, { FC, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Download, Loader2 } from 'lucide-react';
import useWebSocket from '@/hooks/use-websocket';
import { AgentData, AgentType } from '@/services/agents';
import { Candidate } from './types';
import CandidatesTable from './table';
import type { UserResource } from '@clerk/types';
import Header from '@/components/main-header';
import { toast } from '@/hooks/use-toast';
import StripeSubscribeButton from '@/components/stripe-subscription-button';
import { useAuth } from '@clerk/nextjs';
import backendApiInstance from '@/services';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

interface RecruiterAgentProps {
  agent: AgentData;
  chatId?: string;
  user: UserResource;
}

const RECRUITER_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1QpmKfGMELJF59fVIHSTh2zG'
    : 'price_1QpmMaGMELJF59fVFjwEamKG';

const RecruiterAgent: FC<RecruiterAgentProps> = ({ agent, chatId, user }) => {
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [showTable, setShowTable] = useState<boolean>(false);
  const [excelReady, setExcelReady] = useState<boolean>(false);
  const [isExporting, setIsExporting] = useState<boolean>(false);

  const { getToken } = useAuth();

  const handleExport = async () => {
    try {
      setIsExporting(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });

      const response = await backendApiInstance.get(
        `/api/recruiter/${agent.id}/export`,
        {
          responseType: 'blob',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      const blob = new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `candidates_report_${new Date().toISOString().split('T')[0]}.xlsx`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error: any) {
      toast({
        title: 'Export Error',
        description:
          error?.response?.data?.detail ||
          error.message ||
          'Failed to export candidates',
        variant: 'destructive',
      });
    } finally {
      setIsExporting(false);
    }
  };

  useWebSocket((data) => {
    switch (data.action) {
      case 'update':
        if (data.item === 'candidate') {
          setCandidates((prevData) => {
            const candidateIndex = prevData.findIndex(
              (c) => c.id === data.object.id
            );
            if (candidateIndex >= 0) {
              const newData = [...prevData];
              newData[candidateIndex] = {
                ...newData[candidateIndex],
                ...data.object,
              };
              return newData;
            } else {
              return [...prevData, data.object];
            }
          });
        } else if (data.item === 'message') {
          if (data.object.type === 'usage_limit') {
            toast({
              title: 'Limit Reached',
              description: (
                <div className='space-y-2'>
                  <p>{data.object.message}</p>
                  <p>Uploaded: {data.object.uploaded}</p>
                  <p>Limit: {data.object.limit}</p>
                  <StripeSubscribeButton
                    priceId={RECRUITER_PRICE_ID}
                    className='w-full'
                  >
                    Buy more candidate analysis for $19.99
                  </StripeSubscribeButton>
                </div>
              ),
              variant: 'destructive',
              duration: 10000,
            });
          }
          if (data.object.type == 'excel_ready') {
            setExcelReady(true);
          }
        }
        break;
      case 'initial':
        if (data.object.candidates) {
          setCandidates(data.object.candidates);
          setShowTable(true);
          setExcelReady(data.object.excel_ready);
        }
        break;
      default:
        break;
    }
  }, chatId || '');

  return (
    <>
      <div className='flex flex-col h-screen overflow-hidden w-full'>
        <Header
          name=''
          title='Recruiter'
          headerLink='/recruiter'
          agentType={AgentType.RECRUITER}
        />
        <div className='flex-1 overflow-y-auto bg-background'>
          <div className='h-[calc(100vh-4rem)] p-4'>
            {showTable && (
              <Card className='h-full'>
                <CardHeader className='py-4 flex flex-row items-center justify-between'>
                  <CardTitle>
                    Результаты извлечения и оценки кандидатов
                  </CardTitle>
                  <TooltipProvider>
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <span>
                          <Button
                            variant='outline'
                            size='sm'
                            onClick={handleExport}
                            disabled={
                              isExporting ||
                              !excelReady ||
                              candidates.length === 0
                            }
                          >
                            <Download className='mr-2 h-4 w-4' />
                            {isExporting
                              ? 'Экспортируем...'
                              : 'Экспорт в Excel'}
                          </Button>
                        </span>
                      </TooltipTrigger>
                      <TooltipContent>
                        {!candidates.length
                          ? 'Нет данных для экспорта'
                          : !excelReady
                            ? 'Таблица еще не готова, пожалуйста подождите'
                            : 'Нажмите для экспорта в Excel'}
                      </TooltipContent>
                    </Tooltip>
                  </TooltipProvider>
                </CardHeader>
                <CardContent className='p-0'>
                  <div className='h-[calc(100vh-12rem)]'>
                    <div className='h-full overflow-auto border rounded-md'>
                      {candidates.length === 0 ? (
                        <div className='flex items-center justify-center h-full'>
                          <Loader2 className='h-8 w-8 animate-spin' />
                        </div>
                      ) : (
                        <CandidatesTable candidates={candidates} />
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </div>
    </>
  );
};

export default RecruiterAgent;
