import { FC, useState, useCallback } from 'react';
import { toast } from '@/hooks/use-toast';
import { PlusIcon } from 'lucide-react';
import { processMultipleUrls } from '@/lib/utils';
import { Input } from '@/components/ui/input';

interface PasteUrlInputProps {
  links: string[];
  setLinks: React.Dispatch<React.SetStateAction<string[]>>;
}

const PasteUrlInput: FC<PasteUrlInputProps> = ({ links, setLinks }) => {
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
          title: 'Недействительные ссылки',
          description: 'Предоставленный ввод не содержит допустимых HTTPS URL.',
        });
        setCurrentLink('');
        return;
      }

      const chunkSize = 100; // Обработка частями, чтобы предотвратить проблемы с производительностью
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
        Загрузите LinkedIn URL&apos;ы кандидатов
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
          placeholder='https://www.linkedin.com/in/username'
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
