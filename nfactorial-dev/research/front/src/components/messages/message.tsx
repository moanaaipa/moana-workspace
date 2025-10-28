import { FC, useState } from 'react';
import MarkdownRenderer from '../markdown-renderer';
import { Avatar, AvatarFallback, AvatarImage } from '../ui/avatar';
import { Copy, Check, ThumbsUp, ThumbsDown } from 'lucide-react';
import MessageFeedback from './message-feedback-button';

export interface Message {
  id?: string;
  author: 'You' | 'Assistant';
  content: string;
  type: 'text' | 'image' | 'chart' | 'export-file' | 'db-query';
}

export const CopyButton: FC<{ content: string }> = ({ content }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  return (
    <button
      onClick={handleCopy}
      className='p-2 hover:bg-gray-700 rounded-md transition-colors'
      title={copied ? 'Copied!' : 'Copy to clipboard'}
    >
      {copied ? (
        <Check className='h-4 w-4 text-green-400' />
      ) : (
        <Copy className='h-4 w-4 text-gray-400' />
      )}
    </button>
  );
};

interface AgentMessageProps {
  content: string;
  messageId?: string;
  language?: string;
}

export const AgentMessage: FC<AgentMessageProps> = ({
  content,
  language = 'en',
  messageId,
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
      <div className='flex-1 max-w-[80%]'>
        <div className='p-3 bg-gray-800 text-gray-200 rounded-lg relative group'>
          <MarkdownRenderer content={content} />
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
      </div>
    </div>
  );
};

interface HumanMessageProps {
  content: string;
  avatar: string | undefined;
  name: string | null | undefined;
}

export const HumanMessage: FC<HumanMessageProps> = ({
  content,
  avatar,
  name,
}) => {
  return (
    <div className='flex items-start justify-end gap-3 mb-4'>
      <div className='text-white mt-1 rounded-lg max-w-[80%]'>
        <MarkdownRenderer content={content} />
      </div>
      <Avatar className='w-8 h-8'>
        <AvatarImage
          src={avatar}
          alt={name ? name : 'You'}
        />
        <AvatarFallback>{name ? name : 'U'}</AvatarFallback>
      </Avatar>
    </div>
  );
};
