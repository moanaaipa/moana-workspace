'use client';

import { useState } from 'react';
import { useAuth } from '@clerk/nextjs';
import { AgentType, createAgent } from '@/services/agents';
import Header from '@/components/main-header';
import UploadForm from '@/components/nurlan/upload-form';
import { toast } from '@/hooks/use-toast';
import { Button } from '@/components/ui/button';
import { useRouter } from 'next/navigation';
import { Switch } from '@/components/ui/switch';
import { Card, CardContent } from '@/components/ui/card';
import { Search, Code2, Database, LineChart } from 'lucide-react';
import {
  showLimitReachedToast,
  showTrialExpiredToast,
  showWelcomeToast,
} from '@/components/payment-toasts';
import GoogleDriving from '@/components/drive-google-data-analyst';
import Amo from '@/components/amo';

const OLEG_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1Qx50HGMELJF59fV9kk6ePT2'
    : 'price_1QriQnGMELJF59fVTzw8KpXA';

const DataAnalystPage = () => {
  const { getToken } = useAuth();
  const router = useRouter();
  const [agentCreating, setAgentCreating] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [isRussian, setIsRussian] = useState(true);
  const [clickCount, setClickCount] = useState(0);
  const [showHiddenFeatures, setShowHiddenFeatures] = useState(false);

  const features = [
    {
      icon: <Search className='w-5 h-5 text-blue-500' />,
      title: isRussian ? 'Умный Анализ' : 'Smart Analysis',
      description: isRussian
        ? 'Точное понимание ваших запросов и автоматическое планирование анализа'
        : 'Precise understanding of your queries and automatic analysis planning',
    },
    {
      icon: <Database className='w-5 h-5 text-purple-500' />,
      title: isRussian ? 'SQL Аналитика' : 'SQL Analytics',
      description: isRussian
        ? 'Автоматическая генерация SQL-запросов для глубокого анализа данных'
        : 'Automatic SQL query generation for in-depth data analysis',
    },
    {
      icon: <Code2 className='w-5 h-5 text-green-500' />,
      title: isRussian ? 'Python Обработка' : 'Python Processing',
      description: isRussian
        ? 'Продвинутая аналитика с использованием Python для сложных задач'
        : 'Advanced analytics using Python for complex tasks',
    },
    {
      icon: <LineChart className='w-5 h-5 text-orange-500' />,
      title: isRussian ? 'Визуализация' : 'Visualization',
      description: isRussian
        ? 'Создание наглядных графиков и отчетов по результатам анализа'
        : 'Creation of clear graphs and reports based on analysis results',
    },
  ];

  const handleSecretClick = () => {
    const newCount = clickCount + 1;
    setClickCount(newCount);
    if (newCount === 3) {
      setShowHiddenFeatures(true);
      setClickCount(0);
    }
  };

  const upload = async () => {
    if (!files.length) {
      toast({
        title: isRussian
          ? 'Недостаточно информации'
          : 'Insufficient Information',
        description: isRussian
          ? 'Пожалуйста, загрузите хотя бы один файл.'
          : 'Please upload at least one file.',
        variant: 'destructive',
      });
      return;
    }

    setAgentCreating(true);
    getToken({ template: 'base', leewayInSeconds: 300 }).then(async (token) => {
      if (token === null)
        throw new Error(
          isRussian
            ? 'Пожалуйста, войдите снова, чтобы загрузить файлы'
            : 'Please login again to upload files'
        );
      try {
        const agentId = await createAgent({
          files: files,
          links: [],
          token: token,
          agentType: AgentType.OLEG,
          language: isRussian ? 'ru' : 'en',
        });

        router.replace(`/agent/${agentId}`);
      } catch (error: any) {
        if (error.response?.status === 402) {
          const errorData = error.response.data.detail;
          if (errorData.trial_required) {
            showWelcomeToast(OLEG_PRICE_ID, isRussian ? 'ru' : 'en');
          } else if (errorData.trial_expired) {
            showTrialExpiredToast(OLEG_PRICE_ID, isRussian ? 'ru' : 'en');
          } else if (errorData.limit_reached) {
            showLimitReachedToast(OLEG_PRICE_ID, isRussian ? 'ru' : 'en');
          } else {
            toast({
              title: isRussian ? 'Ошибка' : 'Error',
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
        setAgentCreating(false);
      }
    });
  };

  return (
    <div className='min-h-screen flex flex-col flex-grow overflow-hidden'>
      <Header
        title={'Akio'}
        logoUrl='/logo200.png'
        agentType={AgentType.OLEG}
        rightComponent={
          <div className='flex items-center space-x-2'>
            <span>🇺🇸</span>
            <Switch
              checked={isRussian}
              onCheckedChange={setIsRussian}
            />
            <span>🇷🇺</span>
          </div>
        }
      />
      <main className='flex flex-grow flex-col items-center justify-center max-w-4xl mx-auto px-4 py-8'>
        <div className='w-full space-y-8'>
          <div className='text-center space-y-3 mb-8'>
            <h1 className='text-2xl font-bold'>
              {isRussian ? 'ИИ Аналитик Данных' : 'AI Data Analyst'}
            </h1>
            <p className='text-gray-600 max-w-xl mx-auto'>
              {isRussian
                ? 'Загрузите любые данные вашей компании и получите глубокий анализ с помощью ИИ. Напишите нам на support@nfactorial.dev для подключения.'
                : 'Upload any data from your company and get deep AI-powered analysis. Contact support@nfactorial.dev for more information.'}
            </p>
          </div>

          <div className='grid grid-cols-2 gap-4 mb-8'>
            {features.map((feature) => (
              <Card
                key={feature.title}
                className='hover:shadow-lg transition-shadow'
              >
                <CardContent className='p-4 flex items-start space-x-3'>
                  <div className='mt-1'>{feature.icon}</div>
                  <div>
                    <h3 className='font-medium mb-1'>{feature.title}</h3>
                    <p className='text-sm text-gray-600'>
                      {feature.description}
                    </p>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          <div className='max-w-xl mx-auto'>
            {showHiddenFeatures && (
              <UploadForm
                files={files}
                setFiles={setFiles}
                language={isRussian ? 'ru' : 'en'}
              />
            )}
            {files.length > 0 && (
              <Button
                onClick={upload}
                className='w-full mt-4'
                disabled={agentCreating}
              >
                {agentCreating
                  ? isRussian
                    ? 'Обработка...'
                    : 'Processing...'
                  : isRussian
                    ? 'Начать Анализ'
                    : 'Start Analysis'}
              </Button>
            )}
            <p
              className='text-sm text-muted-foreground text-center mt-4'
              onClick={handleSecretClick}
            >
              {isRussian
                ? 'Нет обучения на пользовательских данных. Шифрование при передаче и хранении.'
                : 'No training on user data. Encryption in transit and at rest.'}
            </p>
          </div>
          {showHiddenFeatures && (
            <div>
              <GoogleDriving />
              <Amo language={isRussian ? 'ru' : 'en'} />
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default DataAnalystPage;
