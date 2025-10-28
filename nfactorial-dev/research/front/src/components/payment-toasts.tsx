import { toast } from '@/hooks/use-toast';
import StripeSubscribeButton from './stripe-subscription-button';

export const showWelcomeToast = (priceId: string, language: string = 'en') => {
  const isRussian = language === 'ru';
  toast({
    title: isRussian
      ? 'Активируйте бесплатный период!'
      : 'Activate Your Free Trial!',
    description: (
      <div className='space-y-2'>
        <p className='text-base'>
          {isRussian
            ? 'Начните с бесплатного пробного периода и откройте все возможности'
            : 'Start with a free trial period and unlock all features'}
        </p>
        <div className='flex flex-col space-y-2'>
          <StripeSubscribeButton
            priceId={priceId}
            className='w-full bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600 text-white font-medium rounded-lg py-2 transition-all duration-200 transform hover:scale-102'
          >
            {isRussian
              ? 'Активировать бесплатный период'
              : 'Activate Free Trial'}
          </StripeSubscribeButton>
          <p className='text-sm text-gray-600 text-center'>
            {isRussian
              ? 'Попробуйте все функции бесплатно'
              : 'Try all features for free'}
          </p>
        </div>
      </div>
    ),
    variant: 'default',
  });
};

export const showTrialExpiredToast = (
  priceId: string,
  language: string = 'en'
) => {
  const isRussian = language === 'ru';
  toast({
    title: isRussian
      ? 'Продолжите свое путешествие!'
      : 'Continue Your Journey!',
    description: (
      <div className='space-y-2'>
        <p>
          {isRussian
            ? 'Похоже, ваш пробный период закончился. Продолжайте пользоваться всеми преимуществами!'
            : 'Looks like your trial has ended. Keep enjoying all the benefits!'}
        </p>
        <div className='flex flex-col space-y-2'>
          <StripeSubscribeButton
            priceId={priceId}
            className='w-full bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600 text-white font-medium rounded-lg py-2 transition-all duration-200 transform hover:scale-102'
          >
            {isRussian ? 'Открыть полный доступ' : 'Unlock Full Access'}
          </StripeSubscribeButton>
          <p className='text-sm text-gray-600 text-center'>
            {isRussian
              ? 'Присоединяйтесь к нашему растущему сообществу'
              : 'Join our growing community'}
          </p>
        </div>
      </div>
    ),
    variant: 'default',
  });
};

export const showLimitReachedToast = (
  priceId: string,
  language: string = 'en'
) => {
  const isRussian = language === 'ru';
  toast({
    title: isRussian ? 'Лимит запросов достигнут' : 'Request Limit Reached',
    description: (
      <div className='space-y-2'>
        <p>
          {isRussian
            ? 'Вы достигли лимита бесплатных запросов. Продолжите с полным доступом!'
            : "You've reached your free request limit. Continue with full access!"}
        </p>
        <StripeSubscribeButton
          priceId={priceId}
          className='w-full bg-gradient-to-r from-blue-500 to-purple-500 hover:from-blue-600 hover:to-purple-600 text-white font-medium rounded-lg py-2 transition-all duration-200 transform hover:scale-102'
        >
          {isRussian ? 'Открыть полный доступ' : 'Unlock Full Access'}
        </StripeSubscribeButton>
        <p className='text-sm text-gray-600 text-center'>
          {isRussian
            ? 'Продолжайте без ограничений'
            : 'Continue without limits'}
        </p>
      </div>
    ),
    variant: 'default',
  });
};
