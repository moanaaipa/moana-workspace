import React, { useRef, useState } from 'react';
import { CheckCircle2Icon, CheckIcon, PaperclipIcon } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

const MAX_TOTAL_FILE_SIZE = 100 * 1024 * 1024; // 100MB

interface FileUploadProps {
  placeholder: string;
  file: File | null;
  background: 'card' | 'account' | 'analytics';
  setFile: React.Dispatch<React.SetStateAction<File | null>>;
}

const FileUpload: React.FC<FileUploadProps> = ({
  placeholder,
  file,
  background,
  setFile,
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const { toast } = useToast();

  const validateAndAddFiles = (newFiles: File[]) => {
    if (!newFiles.length) {
      toast({
        variant: 'destructive',
        title: 'Файл не загружен',
        description: `Пожалуйста, загрузите один файл.`,
      });
      setErrorMessage('Файл не загружен');
      return;
    }

    if (newFiles.length > 1) {
      toast({
        variant: 'destructive',
        title: 'Слишком много файлов',
        description: `Вы можете загрузить только один файл.`,
      });
      setErrorMessage('Слишком много файлов');
      return;
    }

    // Calculate total file size
    const newFileSize = newFiles
      .map((file) => file.size)
      .reduce((acc, size) => acc + size, 0);

    if (newFileSize > MAX_TOTAL_FILE_SIZE) {
      toast({
        variant: 'destructive',
        title: 'Слишком большие файлы',
        description: `Превышен лимит общего размера файлов.`,
      });
      setErrorMessage('Превышен лимит общего размера файлов');
      return;
    }

    if (newFiles.length) {
      setErrorMessage(null); // Clear error if valid files are added
      setIsSuccess(true);
      setTimeout(() => {
        setIsSuccess(false);
      }, 900); // Reset success state after 0.9s
    }

    setFile(newFiles[0]);
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const newFiles = Array.from(e.target.files);
      validateAndAddFiles(newFiles);
    }
  };

  const handleDragEnter = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!e.currentTarget.contains(e.relatedTarget as Node)) {
      setIsDragging(false);
    }
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const droppedFiles = Array.from(e.dataTransfer.files);
    validateAndAddFiles(droppedFiles);
  };

  const bgCardUrl = `bg-[url('/kaspi/kaspi-card.png')]`;
  const bgAccountUrl = `bg-[url('/kaspi/kaspi-account.png')]`;
  const bgAnalyticsUrl = `bg-[url('/kaspi/kaspi-analytics.png')]`;
  const bgUrl =
    background === 'card'
      ? bgCardUrl
      : background === 'account'
        ? bgAccountUrl
        : bgAnalyticsUrl;

  return (
    <TooltipProvider>
      <Tooltip delayDuration={200}>
        <TooltipTrigger asChild>
          <div
            onDragEnter={handleDragEnter}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={`flex flex-col items-center justify-end w-[248px] h-[104px] rounded-sm ${bgUrl} bg-contain bg-center bg-no-repeat`}
          >
            <Input
              ref={fileInputRef}
              type='file'
              onChange={handleFileSelect}
              className='hidden'
              accept='.xlsx'
            />
            <>
              {!file ? (
                <>
                  <div className='flex p-2 justify-center md:justify-end'>
                    <Button
                      onClick={() => fileInputRef.current?.click()}
                      className='w-full md:w-auto'
                    >
                      {placeholder}
                    </Button>
                  </div>
                </>
              ) : (
                <>
                  <div className='flex p-2 justify-center md:justify-end'>
                    <Button
                      onClick={() => setFile(null)}
                      className='w-full md:w-auto bg-green-700'
                    >
                      Удалить
                    </Button>
                  </div>
                </>
              )}
            </>
          </div>
        </TooltipTrigger>
        <TooltipContent side='top'>
          <p>Перетащите сюда Excel/PDF или нажмите, чтобы загрузить</p>
          <p className='text-gray-400'>
            1 файл, {MAX_TOTAL_FILE_SIZE / 1024 / 1024}mb
          </p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
};

export default FileUpload;
