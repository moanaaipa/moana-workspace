import { FC } from 'react';
import MessageFeedback from './message-feedback-button';
import { CopyButton } from './message';

interface MessageContainerProps {
  content: string;
  children: React.ReactNode;
  messageId?: string;
  language?: string;
}

export const MessageContainer: FC<MessageContainerProps> = ({
  content,
  children,
  messageId,
  language = 'en',
}) => {
  return (
    <div className='p-3 bg-gray-800 text-gray-200 rounded-lg relative group'>
      {children}

      {messageId && (
        <div className='mt-2 flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity'>
          <CopyButton content={content} />

          <MessageFeedback
            messageId={messageId}
            language={language}
          />
        </div>
      )}
    </div>
  );
};
