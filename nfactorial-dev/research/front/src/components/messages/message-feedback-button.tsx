import React, { useState } from 'react';
import { ThumbsUp, ThumbsDown } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { useAuth } from '@clerk/nextjs';

interface MessageFeedbackProps {
  messageId: string;
  language?: string;
}

const MessageFeedback: React.FC<MessageFeedbackProps> = ({
  messageId,
  language = 'en',
}) => {
  const [feedbackType, setFeedbackType] = useState<'like' | 'dislike' | null>(
    null
  );
  const [feedbackDialogOpen, setFeedbackDialogOpen] = useState(false);
  const [feedbackText, setFeedbackText] = useState('');
  const [feedbackCategory, setFeedbackCategory] = useState<string>('');
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const { getToken } = useAuth();

  const feedbackTypeTexts = {
    satisfying:
      language === 'ru'
        ? 'Что удовлетворило вас в этом ответе?'
        : 'What was satisfying about this response?',
    unsatisfying:
      language === 'ru'
        ? 'Что не удовлетворило вас в этом ответе?'
        : 'What was unsatisfying about this response?',
    categoryLabel:
      language === 'ru'
        ? 'Какой тип проблемы вы хотите сообщить? (опционально)'
        : 'What type of issue do you wish to report? (optional)',
    feedback: language === 'ru' ? 'Обратная связь' : 'Feedback',
    pleaseProvideDetails:
      language === 'ru'
        ? 'Укажите детали: (опционально)'
        : 'Please provide details: (optional)',
    selectPlaceholder: language === 'ru' ? 'Выбрать...' : 'Select...',
    submitText: language === 'ru' ? 'Отправить' : 'Submit',
    cancelText: language === 'ru' ? 'Отмена' : 'Cancel',
    detailsLabel:
      language === 'ru'
        ? 'Укажите детали: (опционально)'
        : 'Please provide details: (optional)',
    submissionNote:
      language === 'ru'
        ? 'Отправка этого отчета отправит всю текущую беседу в nFactorial AI для будущих улучшений.'
        : 'Submitting this report will send the entire current conversation to Anthropic for future improvements to our models.',
    learnMore: language === 'ru' ? 'Узнать больше' : 'Learn More',
  };

  const issueCategories = [
    {
      value: 'inaccurate',
      label:
        language === 'ru' ? 'Неточная информация' : 'Inaccurate information',
    },
    {
      value: 'harmful',
      label:
        language === 'ru' ? 'Вредный или небезопасный' : 'Harmful or unsafe',
    },
    {
      value: 'unhelpful',
      label: language === 'ru' ? 'Не полезный' : 'Not helpful',
    },
    { value: 'other', label: language === 'ru' ? 'Другое' : 'Other' },
  ];

  const handleFeedback = async (type: 'like' | 'dislike') => {
    setFeedbackType(type);
    setFeedbackDialogOpen(true);
  };

  const submitFeedback = async (isLiked: boolean | null = null) => {
    try {
      setSubmitting(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });

      if (!token) {
        toast({
          title:
            language === 'ru' ? 'Ошибка авторизации' : 'Authorization Error',
          description:
            language === 'ru'
              ? 'Пожалуйста, обновите страницу и попробуйте снова.'
              : 'Please refresh the page and try again.',
          variant: 'destructive',
        });
        return;
      }

      await backendApiInstance.post(
        '/api/message/feedback',
        {
          message_id: messageId,
          is_liked: feedbackType === 'like',
          feedback_text: feedbackText.trim() || null,
          feedback_category: feedbackCategory || null,
        },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      setSubmitted(true);
      setFeedbackDialogOpen(false);

      toast({
        title:
          language === 'ru'
            ? 'Спасибо за отзыв!'
            : 'Thank you for your feedback!',
        description:
          language === 'ru'
            ? 'Ваш отзыв помогает нам улучшаться.'
            : 'Your feedback helps us improve.',
      });
    } catch (error) {
      console.error('Error submitting feedback:', error);
      toast({
        title: language === 'ru' ? 'Ошибка' : 'Error',
        description:
          language === 'ru'
            ? 'Не удалось отправить отзыв. Пожалуйста, попробуйте позже.'
            : 'Failed to submit feedback. Please try again later.',
        variant: 'destructive',
      });
    } finally {
      setSubmitting(false);
    }
  };

  if (submitted) {
    return null; // Hide the component after feedback is submitted
  }

  return (
    <>
      <button
        className='p-0 h-8 w-8 flex items-center justify-center rounded-full hover:bg-gray-700'
        onClick={() => handleFeedback('like')}
        aria-label={language === 'ru' ? 'Нравится' : 'Like'}
      >
        <ThumbsUp className='h-4 w-4 text-gray-400' />
      </button>
      <button
        className='p-0 h-8 w-8 flex items-center justify-center rounded-full hover:bg-gray-700'
        onClick={() => handleFeedback('dislike')}
        aria-label={language === 'ru' ? 'Не нравится' : 'Dislike'}
      >
        <ThumbsDown className='h-4 w-4 text-gray-400' />
      </button>

      <Dialog
        open={feedbackDialogOpen}
        onOpenChange={setFeedbackDialogOpen}
      >
        <DialogContent className='sm:max-w-md'>
          <DialogHeader>
            <DialogTitle>{feedbackTypeTexts.feedback}</DialogTitle>
            {feedbackType === 'dislike' && (
              <DialogDescription>
                {feedbackTypeTexts.categoryLabel}
              </DialogDescription>
            )}
          </DialogHeader>

          <div className='space-y-4 py-2'>
            {feedbackType === 'dislike' && (
              <Select
                value={feedbackCategory}
                onValueChange={setFeedbackCategory}
              >
                <SelectTrigger>
                  <SelectValue
                    placeholder={feedbackTypeTexts.selectPlaceholder}
                  />
                </SelectTrigger>
                <SelectContent>
                  {issueCategories.map((category) => (
                    <SelectItem
                      key={category.value}
                      value={category.value}
                    >
                      {category.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}

            <div className='space-y-2'>
              <label className='text-sm text-gray-500'>
                {feedbackTypeTexts.pleaseProvideDetails}
              </label>
              <Textarea
                value={feedbackText}
                onChange={(e) => setFeedbackText(e.target.value)}
                className='min-h-[100px]'
                placeholder={
                  feedbackType === 'like'
                    ? feedbackTypeTexts.satisfying
                    : feedbackTypeTexts.unsatisfying
                }
              />
            </div>

            <p className='text-xs text-gray-500'>
              {feedbackTypeTexts.submissionNote}{' '}
              <a
                href='#'
                className='text-blue-600 hover:underline'
                onClick={(e) => e.preventDefault()}
              >
                {feedbackTypeTexts.learnMore}
              </a>
            </p>
          </div>

          <DialogFooter className='flex justify-between sm:justify-between'>
            <Button
              type='button'
              variant='outline'
              onClick={() => setFeedbackDialogOpen(false)}
              disabled={submitting}
            >
              {feedbackTypeTexts.cancelText}
            </Button>
            <Button
              type='button'
              onClick={() => submitFeedback()}
              disabled={submitting}
            >
              {submitting
                ? language === 'ru'
                  ? 'Отправка...'
                  : 'Submitting...'
                : feedbackTypeTexts.submitText}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
};

export default MessageFeedback;
