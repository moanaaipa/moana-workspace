import React, { useRef, useState } from 'react';
import { CheckCircle2Icon } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

const MAX_TOTAL_FILE_SIZE = 500 * 1024 * 1024; // 500MB
const MAX_FILES = 1000;

interface FileUploadProps {
  files: File[];
  setFiles: React.Dispatch<React.SetStateAction<File[]>>;
}

const FileUpload: React.FC<FileUploadProps> = ({ files, setFiles }) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const { toast } = useToast();

  const validateAndAddFiles = (newFiles: File[]) => {
    if (files.length + newFiles.length > MAX_FILES) {
      toast({
        variant: 'destructive',
        title: 'Слишком много файлов',
        description: `Вы можете загрузить до ${MAX_FILES} файлов.`,
      });
      setErrorMessage('Слишком много файлов');
      return;
    }

    // Calculate total file size
    const totalFileSize = files
      .map((file) => file.size)
      .reduce((acc, size) => acc + size, 0);
    const newFileSize = newFiles
      .map((file) => file.size)
      .reduce((acc, size) => acc + size, 0);

    if (totalFileSize + newFileSize > MAX_TOTAL_FILE_SIZE) {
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

    setFiles((prevFiles) => [...prevFiles, ...newFiles]);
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
    setIsDragging(false);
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

  return (
    <TooltipProvider>
      <Tooltip delayDuration={200}>
        <TooltipTrigger asChild>
          <div
            // onClick={() => fileInputRef.current?.click()}
            onDragEnter={handleDragEnter}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={`flex flex-col md:flex-row w-full border-2 border-dashed rounded-sm ${
              isSuccess
                ? 'border-green-500 bg-green-900'
                : errorMessage
                  ? 'border-red-500'
                  : isDragging
                    ? 'border-blue-500'
                    : 'border-[#5C5F66]'
            } transition-colors duration-300`}
          >
            <Input
              ref={fileInputRef}
              type='file'
              onChange={handleFileSelect}
              className='hidden'
              multiple
              accept='.pdf,.pptx,.jpeg,.jpg,.png,.xls,.json,.xlsx,.csv,.txt,.docx'
            />
            {isDragging ? (
              <div className='text-center w-full'>
                <p className='text-lg text-[#BAC8FF] font-semibold'>
                  Перетащите сюда
                </p>
                <p className='text-sm text-[#BAC8FF] mt-1'>
                  Отпустите файлы для загрузки
                </p>
              </div>
            ) : (
              <>
                {!isSuccess ? (
                  <>
                    <div className='sm:w-full md:w-3/4 p-4 text-center'>
                      <p className='text-sm text-[#C1C2C5]'>
                        Перетащите файлы с резюме сюда
                      </p>
                      <p className='text-xs text-[#909296] mt-1'>
                        Мы обработаем до {MAX_FILES} кандидатов
                      </p>
                      <p className='text-xs text-red-500 mt-1'>
                        {errorMessage}
                      </p>
                    </div>
                    <div className='md:w-1/2 sm:w-full flex items-center justify-center text-sm text-[#5C5F66] p-4'>
                      или
                    </div>
                    <div className='flex p-4 justify-center md:justify-end'>
                      <Button
                        variant='default'
                        onClick={() => fileInputRef.current?.click()}
                        className='bg-[#5C7CFA33] text-[#BAC8FF] w-full md:w-auto self-center'
                      >
                        Загрузить
                      </Button>
                    </div>
                  </>
                ) : (
                  <div className='sm:w-full md:w-1/5 p-4 text-center'>
                    <p className='text-lg text-green-500 font-semibold flex items-center justify-center mt-1'>
                      <CheckCircle2Icon className='w-6 h-6 mr-3' />
                      ОК
                    </p>
                  </div>
                )}
              </>
            )}
          </div>
        </TooltipTrigger>
        <TooltipContent side='bottom'>
          <p>Перетащите файлы или нажмите для загрузки</p>
          <p className='text-gray-400'>
            (Макс {MAX_FILES}, {MAX_TOTAL_FILE_SIZE / 1024 / 1024}мб всего)
          </p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
};

export default FileUpload;
