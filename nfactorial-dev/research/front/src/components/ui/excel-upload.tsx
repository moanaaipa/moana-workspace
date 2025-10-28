import React, { useRef, useState, useCallback } from 'react';
import {
  FileVideo,
  FileAudio,
  Trash2,
  CloudUpload,
  Upload,
  Loader2,
} from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { Progress } from '@/components/ui/progress';
import StripeSubscribeButton from '@/components/stripe-subscription-button';
import backendApiInstance from '@/services';
import GoogleDriveDialog from '../drive';

const MAX_TOTAL_FILE_SIZE = 1000 * 1024 * 1024; // 1GB total
const MAX_FILES = 10;
const ALLOWED_TYPES = [
  'audio/mpeg',
  'audio/wav',
  'audio/ogg',
  'video/mp4',
  'video/webm',
  'video/quicktime',
];

const CALLS_PRICE_ID =
  process.env.NODE_ENV === 'production'
    ? 'price_1QqrwXGMELJF59fVfeTvlXKN'
    : 'price_1QqrvJGMELJF59fVzq4JTAc9';

interface FileUploadProps {
  files: File[];
  setFiles: React.Dispatch<React.SetStateAction<File[]>>;
  onSubmit: (files: File[]) => Promise<void>;
  isProcessing: boolean;
}

const FileUpload: React.FC<FileUploadProps> = ({
  files,
  setFiles,
  onSubmit,
  isProcessing,
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);
  const [pendingFiles, setPendingFiles] = useState<File[]>([]);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const { toast } = useToast();

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getTotalSize = useCallback((fileList: File[]): number => {
    return fileList.reduce((acc, file) => acc + file.size, 0);
  }, []);

  const validateFiles = useCallback(
    (newFiles: File[]): boolean => {
      setErrorMessage(null);

      const invalidFiles = newFiles.filter(
        (file) => !ALLOWED_TYPES.includes(file.type)
      );
      if (invalidFiles.length > 0) {
        const errorMsg = `Only audio (MP3, WAV, OGG) and video (MP4, WebM, QuickTime) files are allowed.`;
        setErrorMessage(errorMsg);
        toast({
          variant: 'destructive',
          title: 'Invalid file type',
          description: errorMsg,
        });
        return false;
      }

      const totalFiles = pendingFiles.length + newFiles.length;
      if (totalFiles > MAX_FILES) {
        const errorMsg = `Maximum ${MAX_FILES} files allowed. Currently trying to add ${totalFiles} files.`;
        setErrorMessage(errorMsg);
        toast({
          variant: 'destructive',
          title: 'Too many files',
          description: errorMsg,
        });
        return false;
      }

      const totalSize = getTotalSize(pendingFiles) + getTotalSize(newFiles);
      if (totalSize > MAX_TOTAL_FILE_SIZE) {
        const errorMsg = `Total size cannot exceed ${formatFileSize(MAX_TOTAL_FILE_SIZE)}. Current total: ${formatFileSize(totalSize)}`;
        setErrorMessage(errorMsg);
        toast({
          variant: 'destructive',
          title: 'Size limit exceeded',
          description: errorMsg,
        });
        return false;
      }

      return true;
    },
    [pendingFiles, getTotalSize, toast]
  );

  const handleFileSelect = useCallback(
    async (e: React.ChangeEvent<HTMLInputElement>) => {
      if (!e.target.files) return;

      const newFiles = Array.from(e.target.files);
      if (!validateFiles(newFiles)) return;

      if (newFiles.length === 1 && pendingFiles.length === 0) {
        setFiles(newFiles);
        setUploadProgress(0);
        try {
          await onSubmit(newFiles);
          setIsSuccess(true);
          setTimeout(() => setIsSuccess(false), 900);
        } catch (error: any) {
          handleUploadError(error);
        }
      } else {
        setPendingFiles((prev) => [...prev, ...newFiles]);
      }
    },
    [pendingFiles, setFiles, onSubmit, validateFiles]
  );

  const handleUploadError = (error: any) => {
    if (error.response?.status === 402) {
      toast({
        title: 'Payment Required',
        description: (
          <div className='space-y-2'>
            <p>You have reached your analysis limit.</p>
            <StripeSubscribeButton
              priceId={CALLS_PRICE_ID}
              className='w-full'
            >
              Buy more analysis for $4.99
            </StripeSubscribeButton>
          </div>
        ),
        variant: 'default',
        duration: 150000,
      });
    } else {
      const errorMsg =
        error instanceof Error ? error.message : 'Please try again';
      setErrorMessage(errorMsg);
      toast({
        variant: 'destructive',
        title: 'Upload failed',
        description: errorMsg,
      });
    }
  };

  const removeFile = useCallback((index: number) => {
    setPendingFiles((prev) => prev.filter((_, i) => i !== index));
    setErrorMessage(null);
  }, []);

  const handleSubmit = useCallback(async () => {
    if (pendingFiles.length === 0) return;

    setUploadProgress(0);
    try {
      setFiles(pendingFiles);
      await onSubmit(pendingFiles);
      setPendingFiles([]);
      setIsSuccess(true);
      setTimeout(() => setIsSuccess(false), 900);
    } catch (error: any) {
      handleUploadError(error);
    }
  }, [pendingFiles, setFiles, onSubmit]);

  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!e.currentTarget.contains(e.relatedTarget as Node)) {
      setIsDragging(false);
    }
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setIsDragging(false);

      const newFiles = Array.from(e.dataTransfer.files);
      if (!validateFiles(newFiles)) return;

      if (newFiles.length === 1 && pendingFiles.length === 0) {
        setFiles(newFiles);
        onSubmit(newFiles).catch(handleUploadError);
      } else {
        setPendingFiles((prev) => [...prev, ...newFiles]);
      }
    },
    [pendingFiles, setFiles, onSubmit, validateFiles]
  );

  const usedSpace = getTotalSize(pendingFiles);
  const spacePercentage = (usedSpace / MAX_TOTAL_FILE_SIZE) * 100;

  return (
    <div className='w-full space-y-4'>
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <div
              onDragEnter={handleDragEnter}
              onDragOver={(e) => {
                e.preventDefault();
                e.stopPropagation();
              }}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              className={`
                flex flex-col items-center w-full border-2 border-dashed 
                rounded-lg p-6 transition-colors duration-300
                ${
                  isSuccess
                    ? 'border-green-500 bg-green-500/10'
                    : errorMessage
                      ? 'border-red-500 bg-red-500/10'
                      : isDragging
                        ? 'border-blue-500 bg-blue-500/10'
                        : 'border-gray-400'
                }
              `}
            >
              <Input
                ref={fileInputRef}
                type='file'
                onChange={handleFileSelect}
                className='hidden'
                multiple
                accept='audio/*,video/*'
              />

              {isDragging ? (
                <div className='text-center w-full'>
                  <p className='text-lg text-blue-500 font-semibold'>
                    Drop files here
                  </p>
                  <p className='text-sm text-gray-500 mt-1'>
                    Release to upload
                  </p>
                </div>
              ) : (
                <div className='flex flex-col items-center gap-4'>
                  <div className='p-4 rounded-full'>
                    <CloudUpload className='w-10 h-10 text-gray-400' />
                  </div>
                  <div className='text-center'>
                    <p className='text-sm text-gray-600'>
                      Drag & drop audio or video files
                    </p>
                    <p className='text-xs text-gray-400 mt-1'>
                      MP3, WAV, MP4, WebM up to{' '}
                      {formatFileSize(MAX_TOTAL_FILE_SIZE)}
                    </p>
                    {errorMessage && (
                      <p className='text-xs text-red-500 mt-1'>
                        {errorMessage}
                      </p>
                    )}
                  </div>
                  <div className='flex gap-2'>
                    <Button
                      variant='outline'
                      onClick={() => fileInputRef.current?.click()}
                      disabled={isProcessing}
                    >
                      Browse Files
                    </Button>
                    <GoogleDriveDialog />
                  </div>
                </div>
              )}
            </div>
          </TooltipTrigger>
          <TooltipContent side='bottom'>
            <p>Upload up to {MAX_FILES} files</p>
            <p className='text-gray-400'>
              Total size: {formatFileSize(MAX_TOTAL_FILE_SIZE)}
            </p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>

      {(isProcessing || uploadProgress > 0) && (
        <div className='space-y-2'>
          <Progress
            value={uploadProgress}
            className='h-2'
          />
          <p className='text-sm text-gray-500 text-center'>
            {isProcessing ? 'Processing...' : `Uploading: ${uploadProgress}%`}
          </p>
        </div>
      )}

      {pendingFiles.length > 0 && (
        <div className='space-y-4'>
          <div className='space-y-2'>
            <div className='flex justify-between text-sm text-gray-500'>
              <span>Storage used</span>
              <span>
                {formatFileSize(usedSpace)} /{' '}
                {formatFileSize(MAX_TOTAL_FILE_SIZE)}
              </span>
            </div>
            <Progress value={spacePercentage} />
          </div>

          <div className='space-y-2'>
            {pendingFiles.map((file, index) => (
              <div
                key={`${file.name}-${index}`}
                className='flex items-center justify-between p-3 bg-muted/50 rounded-lg'
              >
                <div className='flex items-center gap-3'>
                  {file.type.startsWith('video/') ? (
                    <FileVideo className='w-5 h-5 text-blue-500' />
                  ) : (
                    <FileAudio className='w-5 h-5 text-green-500' />
                  )}
                  <div>
                    <p className='text-sm font-medium truncate max-w-[200px]'>
                      {file.name}
                    </p>
                    <p className='text-xs text-gray-500'>
                      {formatFileSize(file.size)}
                    </p>
                  </div>
                </div>
                <Button
                  variant='ghost'
                  size='sm'
                  onClick={() => removeFile(index)}
                  disabled={isProcessing}
                  className='text-gray-500 hover:text-red-500'
                >
                  <Trash2 className='w-4 h-4' />
                </Button>
              </div>
            ))}
          </div>

          <Button
            className='w-full'
            onClick={handleSubmit}
            disabled={pendingFiles.length === 0 || isProcessing}
          >
            {isProcessing ? (
              <>
                <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                Processing...
              </>
            ) : (
              <>
                <Upload className='mr-2 h-4 w-4' />
                Upload {pendingFiles.length} Files
              </>
            )}
          </Button>
        </div>
      )}
    </div>
  );
};

export default FileUpload;
