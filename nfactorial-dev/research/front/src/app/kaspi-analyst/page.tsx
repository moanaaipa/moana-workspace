'use client';

import { useState } from 'react';
import { useAuth } from '@clerk/nextjs';
import { AgentType, createAgent } from '@/services/agents';
import Header from '@/components/main-header';
import KaspiUploadForm from '@/components/kaspi/kaspi-upload';
import { toast } from '@/hooks/use-toast';
import { Button } from '@/components/ui/button';
import { useRouter } from 'next/navigation';
import {
  showLimitReachedToast,
  showTrialExpiredToast,
  showWelcomeToast,
} from '@/components/payment-toasts';

const KASPI_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1QquZmGMELJF59fVOXnEFnbN'
    : 'price_1QqucdGMELJF59fVcQpSq47w';

const FinancierPage = () => {
  const { getToken } = useAuth();
  const router = useRouter();
  const [agentCreating, setAgentCreating] = useState(false);
  const [detailedInfo, setDetailedInfo] = useState<File | null>(null);
  const [accountDetails, setAccountDetails] = useState<File | null>(null);
  const [cardDetails, setCardDetails] = useState<File | null>(null);

  const upload = async () => {
    if (!detailedInfo && !accountDetails && !cardDetails) {
      toast({
        title: 'Недостаточно информации',
        description: 'Пожалуйста, загрузите хотя бы один файл.',
        variant: 'destructive',
      });
      return;
    }

    const detailedInfoName = detailedInfo?.name.replace(
      /(.*)(\..*)/,
      'detailed_info$2'
    );
    const accountDetailsName = accountDetails?.name.replace(
      /(.*)(\..*)/,
      'account_details$2'
    );
    const cardDetailsName = cardDetails?.name.replace(
      /(.*)(\..*)/,
      'card_details$2'
    );
    const detailedInfoWithNewName = detailedInfo
      ? new File([detailedInfo], detailedInfoName || 'detailed_info', {
          type: detailedInfo?.type,
        })
      : null;
    const accountDetailsWithNewName = accountDetails
      ? new File([accountDetails], accountDetailsName || 'account_details', {
          type: accountDetails?.type,
        })
      : null;
    const cardDetailsWithNewName = cardDetails
      ? new File([cardDetails], cardDetailsName || 'card_details', {
          type: cardDetails?.type,
        })
      : null;

    setAgentCreating(true);
    getToken({ template: 'base', leewayInSeconds: 300 }).then(async (token) => {
      if (token === null)
        throw new Error('Пожалуйста, войдите снова, чтобы загрузить файлы');
      try {
        const agentId = await createAgent({
          files: [
            detailedInfoWithNewName,
            accountDetailsWithNewName,
            cardDetailsWithNewName,
          ].filter((file) => file !== null),
          links: [],
          token: token,
          agentType: AgentType.ELVIRA,
          language: 'ru',
        });

        router.replace(`/agent/${agentId}`);
      } catch (error: any) {
        if (error.response?.status === 402) {
          const errorData = error.response.data.detail;
          if (errorData.trial_required) {
            showWelcomeToast(KASPI_PRICE_ID, 'ru');
          } else if (errorData.trial_expired) {
            showTrialExpiredToast(KASPI_PRICE_ID, 'ru');
          } else if (errorData.limit_reached) {
            showLimitReachedToast(KASPI_PRICE_ID, 'ru');
          } else {
            toast({
              title: 'Ошибка',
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
      <Header title='Kaspi Analyst' />
      <main className='flex flex-grow flex-col items-center justify-center gap-4 p-4'>
        <div className='grid md:grid-cols-3 grid-cols-1 gap-4'>
          <KaspiUploadForm
            background='analytics'
            placeholder='Загрузить аналитику (Excel)'
            file={detailedInfo}
            setFile={setDetailedInfo}
          />
          <KaspiUploadForm
            background='account'
            placeholder='Загрузить выписку (Excel)'
            file={accountDetails}
            setFile={setAccountDetails}
          />
          <KaspiUploadForm
            background='card'
            placeholder='Загрузить выписку (Excel)'
            file={cardDetails}
            setFile={setCardDetails}
          />
        </div>
        {(detailedInfo || accountDetails || cardDetails) && (
          <Button
            onClick={upload}
            className='max-w-sm md:w-full'
            disabled={agentCreating}
          >
            {agentCreating ? 'Отправка...' : 'Отправить'}
          </Button>
        )}
        <p className='text-muted-foreground text-center'>
          Нет обучения на пользовательских данных. Шифрование при передаче и
          хранении.
        </p>
      </main>
    </div>
  );
};

export default FinancierPage;
