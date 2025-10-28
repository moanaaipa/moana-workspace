import { FC } from 'react';
import { MessageContainer } from './message-container';
import { Avatar, AvatarFallback, AvatarImage } from '../ui/avatar';

const ImageMessage: FC<{
  content: string;
  messageId?: string;
  language?: string;
}> = ({ content, messageId, language = 'en' }) => {
  return (
    <div className='flex items-start gap-3 mb-4'>
      <Avatar className='w-8 h-8'>
        <AvatarImage
          src='/logo200.png'
          alt='AI Assistant'
        />
        <AvatarFallback>AI</AvatarFallback>
      </Avatar>
      <div className='flex-1 max-w-[80%]'>
        <MessageContainer
          content={content}
          messageId={messageId}
          language={language}
        >
          <img
            src={`data:image/png;base64,${content}`}
            alt='Generated AI Image'
            className='rounded-md w-full'
          />
        </MessageContainer>
      </div>
    </div>
  );
};

export default ImageMessage;
