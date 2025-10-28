import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import {
  showLimitReachedToast,
  showTrialExpiredToast,
  showWelcomeToast,
} from '@/components/payment-toasts';

export const authenticate = async (
  token: string,
  agentId: string,
  priceId: string
) => {
  try {
    const currentPath = `/agent/${agentId}`;
    const stateData = { redirect: currentPath };
    const state = encodeURIComponent(JSON.stringify(stateData));

    const response = await backendApiInstance.get(
      `/api/google/auth?state=${state}`,
      {
        headers: { Authorization: `Bearer ${token}` },
      }
    );

    const data = response.data;

    if (data.auth_url) {
      window.location.href = data.auth_url; // Redirect user to Google authentication
    } else {
      throw new Error('Failed to get authentication URL');
    }
  } catch (error: any) {
    if (error.response?.status === 402) {
      const errorData = error.response.data.detail;
      if (errorData.trial_required) {
        showWelcomeToast(priceId, 'ru');
      } else if (errorData.trial_expired) {
        showTrialExpiredToast(priceId, 'ru');
      } else if (errorData.limit_reached) {
        showLimitReachedToast(priceId, 'ru');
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
  }
};
