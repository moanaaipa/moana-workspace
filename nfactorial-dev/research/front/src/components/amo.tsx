import React, { useState, useEffect } from 'react';
import { Button } from './ui/button';
import { toast } from '@/hooks/use-toast';
import { BACKEND_URL } from '@/services';
import { useAuth } from '@clerk/nextjs';
import { AgentType, createAgent } from '@/services/agents';
import {
  showLimitReachedToast,
  showTrialExpiredToast,
  showWelcomeToast,
} from '@/components/payment-toasts';

const OLEG_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1Qx50HGMELJF59fV9kk6ePT2'
    : 'price_1QriQnGMELJF59fVTzw8KpXA';

const Amo = ({ language }: { language: string }) => {
  const { getToken } = useAuth();

  const authenticate = async () => {
    getToken({ template: 'base', leewayInSeconds: 300 }).then(async (token) => {
      if (token === null) throw new Error('Please login again');
      try {
        const agentId = await createAgent({
          files: [],
          links: [],
          token: token,
          agentType: AgentType.OLEG,
          language: language,
        });
        const url_array = [
          'https://www.amocrm.ru/oauth/',
          '?state=',
          agentId,
          '&name=',
          'nFactorial AI',
          '&description=',
          'ИИ Дата Аналитик. ID агента: ' + agentId,
          '&redirect_uri=',
          'https://research.nfactorial.dev/amo/callback',
          // '&secrets_uri=', 'https://api.nfactorial.dev/api/amo/secrets',
          '&secrets_uri=',
          'https://api.nfactorial.dev/api/amo/debug',
          '&logo=',
          'https://i.postimg.cc/cC0VP6zv/logo-400-272.png',
          '&scopes[]=',
          'crm',
        ];
        window.location.href = url_array.join('');
      } catch (error: any) {
        if (error.response?.status === 402) {
          const errorData = error.response.data.detail;
          if (errorData.trial_required) {
            showWelcomeToast(OLEG_PRICE_ID, language);
          } else if (errorData.trial_expired) {
            showTrialExpiredToast(OLEG_PRICE_ID, language);
          } else if (errorData.limit_reached) {
            showLimitReachedToast(OLEG_PRICE_ID, language);
          } else {
            toast({
              title: language === 'ru' ? 'Ошибка' : 'Error',
              description: `${error.response.data.detail.message}`,
              variant: 'destructive',
            });
          }
        } else {
          toast({
            title: language === 'ru' ? 'Ошибка' : 'Error',
            variant: 'destructive',
            description:
              error.response?.data?.detail?.message ||
              error.response?.data?.detail ||
              error.message,
            duration: 5000,
          });
        }
      }
    });
  };

  return (
    <Button
      variant='outline'
      onClick={authenticate}
    >
      {language === 'ru' ? 'Подключить AmoCRM' : 'Connect AmoCRM'}
    </Button>
  );
};

export default Amo;
