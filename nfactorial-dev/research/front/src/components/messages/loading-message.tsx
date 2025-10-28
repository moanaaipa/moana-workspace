import { FC } from 'react';
import { MessageContainer } from './message-container';
import { Avatar, AvatarFallback, AvatarImage } from '../ui/avatar';
import { Loader2 } from 'lucide-react';

interface LoadingAgentMessageProps {
  loadingMessage: string;
  status?: string;
}

const LoadingAgentMessage: FC<LoadingAgentMessageProps> = ({
  loadingMessage,
  status = 'thinking',
}) => {
  return (
    <div className='flex items-start gap-3 mb-4'>
      <Avatar className='w-8 h-8'>
        <AvatarImage
          src='/logo200.png'
          alt='AI Assistant'
        />
        <AvatarFallback>AI</AvatarFallback>
      </Avatar>
      <div className='bg-gray-800 text-gray-200 rounded-lg p-3 max-w-[80%]'>
        <div className='flex items-center gap-2'>
          {status === 'thinking' && (
            <Loader2 className='h-4 w-4 animate-spin text-blue-500 flex-shrink-0' />
          )}
          <span className={status === 'thinking' ? 'animate-pulse' : ''}>
            {loadingMessage}
          </span>
        </div>
      </div>
    </div>
  );
};

export default LoadingAgentMessage;
