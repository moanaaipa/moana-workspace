import React, { useEffect } from 'react';
import { CheckCircle2, FileAudio, FileVideo } from 'lucide-react';
import { Progress } from '@/components/ui/progress';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';

interface ProcessingStatusProps {
  isVisible: boolean;
  fileName?: string;
  fileType?: string;
  checkDownloads: boolean;
  onReset: () => void;
  error?: string | null;
  uploadProgress: number;
  isUploading: boolean;
}

const ProcessingStatus: React.FC<ProcessingStatusProps> = ({
  isVisible,
  fileName,
  fileType,
  checkDownloads,
  onReset,
  error,
  uploadProgress,
  isUploading,
}) => {
  useEffect(() => {
    const handleBeforeUnload = (event: BeforeUnloadEvent) => {
      if (isUploading) {
        event.preventDefault();
        event.returnValue =
          'Your files are still being uploaded. Are you sure you want to leave?';
      }
    };

    window.addEventListener('beforeunload', handleBeforeUnload);
    return () => {
      window.removeEventListener('beforeunload', handleBeforeUnload);
    };
  }, [isUploading]);

  // Hide component if there's an error or not visible
  if (error || !isVisible) {
    return null;
  }

  // Hide component when upload is complete and not in downloads check mode
  if (!isUploading && uploadProgress === 100 && !checkDownloads) {
    return null;
  }

  const isAudioFile = fileType?.startsWith('audio/');
  const isVideoFile = fileType?.startsWith('video/');

  return (
    <Card className='w-full max-w-md p-6 space-y-4'>
      <div className='space-y-4'>
        {fileName && (
          <div className='flex items-start gap-3'>
            <div className='flex-shrink-0'>
              {isVideoFile ? (
                <FileVideo className='h-8 w-8 text-blue-500' />
              ) : isAudioFile ? (
                <FileAudio className='h-8 w-8 text-green-500' />
              ) : null}
            </div>
            <div className='flex-grow min-w-0'>
              <div className='flex items-center justify-between gap-2'>
                <p className='text-sm font-medium text-foreground truncate'>
                  {fileName}
                </p>
                {checkDownloads && (
                  <CheckCircle2 className='h-4 w-4 text-green-500 flex-shrink-0' />
                )}
              </div>
            </div>
          </div>
        )}

        <div className='space-y-2'>
          <Progress
            value={uploadProgress}
            className='h-2'
          />
          <div className='flex justify-between text-xs text-muted-foreground'>
            <span>
              {isUploading
                ? 'Uploading...'
                : checkDownloads
                  ? 'Completed'
                  : uploadProgress === 100
                    ? 'Upload complete'
                    : 'Preparing upload'}
            </span>
            <span>{Math.round(uploadProgress)}%</span>
          </div>
        </div>
      </div>

      {checkDownloads && (
        <div className='space-y-3 pt-2'>
          <p className='text-sm text-center text-muted-foreground'>
            Your analysis is complete! Check your Downloads folder for the
            report.
          </p>
          <Button
            onClick={onReset}
            className='w-full'
            variant='outline'
          >
            Process Another File
          </Button>
        </div>
      )}
    </Card>
  );
};

export default ProcessingStatus;
