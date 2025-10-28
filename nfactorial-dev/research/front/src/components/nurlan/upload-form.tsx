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
const MAX_FILES = 10;

interface FileUploadProps {
  files: File[];
  language: 'ru' | 'en';
  setFiles: React.Dispatch<React.SetStateAction<File[]>>;
}

const FileUpload: React.FC<FileUploadProps> = ({
  files,
  setFiles,
  language,
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const { toast } = useToast();

  const validateAndAddFiles = (newFiles: File[]) => {
    if (files.length + newFiles.length > MAX_FILES) {
      toast({
        variant: 'destructive',
        title: language === 'ru' ? 'Слишком много файлов' : 'Too many files',
        description:
          language === 'ru'
            ? `Вы можете загрузить не более ${MAX_FILES} файлов.`
            : `You can upload up to ${MAX_FILES} files.`,
      });
      setErrorMessage(
        language === 'ru' ? 'Слишком много файлов' : 'Too many files'
      );
      return;
    }

    const totalFileSize = files
      .map((file) => file.size)
      .reduce((acc, size) => acc + size, 0);
    const newFileSize = newFiles
      .map((file) => file.size)
      .reduce((acc, size) => acc + size, 0);

    if (totalFileSize + newFileSize > MAX_TOTAL_FILE_SIZE) {
      toast({
        variant: 'destructive',
        title: language === 'ru' ? 'Слишком большие файлы' : 'Files too large',
        description:
          language === 'ru'
            ? 'Превышен общий размер файлов.'
            : 'Total file size exceeded.',
      });
      setErrorMessage(
        language === 'ru'
          ? 'Превышен общий размер файлов'
          : 'Total file size exceeded'
      );
      return;
    }

    if (newFiles.length) {
      setErrorMessage(null);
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

  return (
    <TooltipProvider>
      <Tooltip delayDuration={200}>
        <TooltipTrigger asChild>
          <div
            onDragEnter={handleDragEnter}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={`flex flex-col items-center justify-center md:flex-row w-full border-2 border-dashed rounded-sm min-h-32 ${
              files.length > 0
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
              accept='.xlsx'
            />
            <>
              {files.length === 0 ? (
                <>
                  <div className='sm:w-full md:w-3/4 p-4 text-center'>
                    <p className='text-sm text-[#C1C2C5]'>
                      {language === 'ru'
                        ? 'Перетащите Excel файлы сюда'
                        : 'Drop Excel files here'}
                    </p>
                    <p className='text-xs text-[#909296] mt-1'>.xlsx</p>
                    <p className='text-xs text-red-500 mt-1'>{errorMessage}</p>
                  </div>
                  <div className='md:w-1/2 sm:w-full flex items-center justify-center text-sm text-[#5C5F66] p-4'>
                    {language === 'ru' ? 'или' : 'or'}
                  </div>
                  <div className='flex p-4 justify-center md:justify-end'>
                    <Button
                      variant='default'
                      onClick={() => fileInputRef.current?.click()}
                      className='bg-[#5C7CFA33] text-[#BAC8FF] w-full md:w-auto'
                    >
                      {language === 'ru' ? 'Загрузить' : 'Upload'}
                    </Button>
                  </div>
                </>
              ) : (
                <div className='w-full p-4 text-center justify-center'>
                  <p className='text-lg text-green-500 font-semibold flex items-center justify-center text-center'>
                    <CheckCircle2Icon className='w-6 h-6 mr-3' />
                    {files.length}{' '}
                    {language === 'ru'
                      ? files.length === 1
                        ? 'файл выбран'
                        : files.length >= 5
                          ? 'файлов выбрано'
                          : 'файла выбрано'
                      : files.length === 1
                        ? 'file selected'
                        : 'files selected'}
                  </p>
                </div>
              )}
            </>
          </div>
        </TooltipTrigger>
        <TooltipContent side='top'>
          <p>
            {language === 'ru'
              ? 'Перетащите файлы или нажмите для загрузки'
              : 'Drop files or click to upload'}
          </p>
          <p className='text-gray-400'>
            {language === 'ru'
              ? `(Максимум ${MAX_FILES}, ${MAX_TOTAL_FILE_SIZE / 1024 / 1024}мб всего)`
              : `(Maximum ${MAX_FILES}, ${MAX_TOTAL_FILE_SIZE / 1024 / 1024}MB total)`}
          </p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
};

export default FileUpload;
