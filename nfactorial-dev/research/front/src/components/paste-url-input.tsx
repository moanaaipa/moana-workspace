import { FC, useState, useCallback } from 'react';
import { Input } from './ui/input';
import { toast } from '@/hooks/use-toast';
import { PlusIcon } from 'lucide-react';
import { processMultipleUrls } from '@/lib/utils';
import { AgentType } from '@/services/agents';

interface PasteUrlInputProps {
  links: string[];
  setLinks: React.Dispatch<React.SetStateAction<string[]>>;
  agentType?: AgentType;
}

const PasteUrlInput: FC<PasteUrlInputProps> = ({
  links,
  setLinks,
  agentType = AgentType.FURY,
}) => {
  const [currentLink, setCurrentLink] = useState('');
  const [isError, setIsError] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);

  const handleAddLink = useCallback(() => {
    if (currentLink.trim() !== '') {
      const newLinks = processMultipleUrls(currentLink);

      if (newLinks.length === 0) {
        setIsError(true);
        setTimeout(() => setIsError(false), 1000);
        toast({
          variant: 'destructive',
          title: 'Invalid Links',
          description: 'The provided input contains no valid HTTPS URLs.',
        });
        setCurrentLink('');
        return;
      }

      const chunkSize = 100; // Process in chunks to prevent performance issues
      for (let i = 0; i < newLinks.length; i += chunkSize) {
        const chunk = newLinks.slice(i, i + chunkSize);
        setLinks((prevLinks) => Array.from(new Set([...prevLinks, ...chunk])));
      }

      setIsSuccess(true);
      setTimeout(() => setIsSuccess(false), 1000);
      setCurrentLink('');
    }
  }, [currentLink, links, setLinks]);

  return (
    <div className='flex flex-col w-full'>
      <h3 className='text-[#C1C2C5] mb-2'>
        {agentType == AgentType.RECRUITER
          ? `Upload candidates' LinkedIn URLs`
          : 'Enter the URLs you want to crawl'}
      </h3>
      <div
        className={`relative flex items-center border rounded-sm ${
          isError
            ? 'border-red-500'
            : isSuccess
              ? 'border-green-500 bg-[#51CF66]'
              : 'border-[#5C5F66]'
        } transition-colors duration-300`}
      >
        <Input
          id='urlInput'
          className='text-sm text-[#5C5F66] rounded-sm'
          placeholder='https://'
          onChange={(e) => setCurrentLink(e.target.value)}
          type='url'
          onKeyUp={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              handleAddLink();
            }
          }}
          value={currentLink}
        />
        <button
          className='absolute right-3 top-1/2 -translate-y-1/2 cursor-pointer hover:text-primary'
          onClick={handleAddLink}
        >
          <PlusIcon className='w-5 h-5' />
        </button>
      </div>
    </div>
  );
};

export default PasteUrlInput;
