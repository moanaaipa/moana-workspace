'use client';

import * as React from 'react';
import { X, FileText, Upload, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter } from '@/components/ui/card';
import backendApiInstance from '@/services';
import { useState } from 'react';
import { useAuth } from '@clerk/nextjs';
import { cn, truncateFileName } from '@/lib/utils';
import { toast } from '@/hooks/use-toast';
import StripeSubscribeButton from '@/components/stripe-subscription-button';

const LIBRARIAN_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1QkQ2UGMELJF59fVan9VDIrb'
    : 'price_1QkOlOGMELJF59fVc1WWGmDb';

interface FileComponentProps {
  file: File;
  onRemove: () => void;
}

const FileComponent: React.FC<FileComponentProps> = ({ file, onRemove }) => {
  const maxWidth = 128;
  const truncatedName = truncateFileName(file.name, maxWidth, maxWidth - 44);

  return (
    <div className='flex items-center gap-2 bg-secondary/80 px-3 py-1.5 rounded-full w-fit'>
      <div className='h-4 w-4 flex items-center justify-center flex-shrink-0'>
        <FileText className='h-4 w-4 text-yellow-400' />
      </div>
      <span
        className='text-sm text-foreground/80 truncate'
        style={{ maxWidth: `${maxWidth - 44}px` }}
        title={file.name}
      >
        {truncatedName}
      </span>
      <Button
        size='icon'
        variant='destructive'
        onClick={onRemove}
        className='ml-2'
      >
        <X className='h-4 w-4' />
      </Button>
    </div>
  );
};

interface FileUploadProps {
  label: string;
  files: File[];
  setFiles: React.Dispatch<React.SetStateAction<File[]>>;
  disabled?: boolean;
}

const FileUpload: React.FC<FileUploadProps> = ({
  label,
  files,
  setFiles,
  disabled,
}) => {
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = React.useRef<HTMLInputElement>(null);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (event.target.files && event.target.files.length > 0) {
      const selectedFiles = Array.from(event.target.files);
      const pdfFiles = selectedFiles.filter(
        (file) => file.type === 'application/pdf'
      );

      if (pdfFiles.length === selectedFiles.length) {
        setFiles(pdfFiles);
      } else {
        toast({
          title: 'Invalid File Type',
          description: 'Please upload only PDF files.',
          variant: 'destructive',
        });
      }
    }
  };

  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault();
    setDragOver(false);

    const droppedFiles = Array.from(event.dataTransfer.files);
    const pdfFiles = droppedFiles.filter(
      (file) => file.type === 'application/pdf'
    );

    if (pdfFiles.length > 0) {
      setFiles(pdfFiles);
    } else {
      toast({
        title: 'Invalid File Type',
        description: 'Please upload only PDF files.',
        variant: 'destructive',
      });
    }
  };

  return (
    <div>
      <h4 className='text-sm font-medium mb-2'>{label}</h4>
      <div
        className={cn(
          'flex flex-col items-center justify-center rounded-lg border border-dashed p-8 transition-colors',
          dragOver
            ? 'border-primary bg-secondary/40'
            : 'border-muted-foreground/25',
          'hover:border-primary/50'
        )}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
      >
        <div className='flex flex-col items-center justify-center text-center'>
          <Upload className='h-10 w-10 text-muted-foreground mb-4' />
          <h3 className='text-lg font-semibold mb-1'>
            Drop your PDF files here
          </h3>
          <p className='text-sm text-muted-foreground mb-4'>
            or click to select files
          </p>
          <Button
            variant='secondary'
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled}
          >
            Choose Files
          </Button>
          <input
            ref={fileInputRef}
            type='file'
            onChange={handleFileChange}
            accept='.pdf'
            multiple
            className='hidden'
          />
        </div>
      </div>

      {files.length > 0 && (
        <div className='mt-4 space-y-3'>
          <h4 className='text-sm font-medium'>Selected Files</h4>
          <div className='flex flex-wrap gap-2 max-h-[10rem] overflow-y-auto p-2 rounded-md bg-secondary/30'>
            {files.map((file, index) => (
              <FileComponent
                key={index}
                file={file}
                onRemove={() => setFiles(files.filter((_, i) => i !== index))}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

interface UploadReportFormProps {
  files: File[];
  setFiles: React.Dispatch<React.SetStateAction<File[]>>;
  questionFile: File | null;
  setQuestionFile: React.Dispatch<React.SetStateAction<File | null>>;
  reportStatus: string | null | undefined;
  setReportStatus: React.Dispatch<React.SetStateAction<string | null>>;
}

export default function UploadReportForm({
  files,
  setFiles,
  questionFile,
  setQuestionFile,
  reportStatus,
  setReportStatus,
}: UploadReportFormProps) {
  const [uploading, setUploading] = useState(false);
  const [auditFormHidden, setAuditFormHidden] = useState(false);
  const [questionFormHidden, setQuestionFormHidden] = useState(false);
  const { getToken } = useAuth();

  const handleUpload = async () => {
    if (!questionFile || files.length === 0) {
      setReportStatus('error');
      toast({
        title: 'Missing Files',
        description: 'Both question file and source files are required.',
        variant: 'destructive',
      });
      return;
    }
    setUploading(true);
    setReportStatus('processing');

    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      const formData = new FormData();
      formData.append('question_file', questionFile);
      files.forEach((file) => formData.append('files', file));

      await backendApiInstance.post('/api/upload_audit', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
          Authorization: `Bearer ${token}`,
        },
      });

      setReportStatus('processing');
      setFiles([]);
      setQuestionFile(null);
    } catch (error: any) {
      setReportStatus('error');
      console.error('Error uploading files:', error);

      if (error.response?.status === 402) {
        const errorData = error.response.data.detail;
        toast({
          title: 'Subscription Required',
          description: (
            <div className='space-y-2'>
              <p>{errorData.message}</p>
              {errorData.usage_stats && (
                <p className='text-sm text-muted-foreground'>
                  Input pages:{' '}
                  {errorData.usage_stats.input_files_pages_uploaded}/
                  {errorData.usage_stats.input_files_pages_limit} | Question
                  pages: {errorData.usage_stats.question_files_pages_uploaded}/
                  {errorData.usage_stats.question_files_pages_limit}
                </p>
              )}
              <StripeSubscribeButton
                priceId={LIBRARIAN_PRICE_ID}
                className='mt-2 w-full'
              >
                Upgrade to Continue ($19.99/month)
              </StripeSubscribeButton>
            </div>
          ),
          variant: 'destructive',
          duration: 10000,
        });
      } else if (error.response?.status === 413) {
        toast({
          title: 'Files Too Large',
          description: 'The uploaded files exceed the maximum size limit.',
          variant: 'destructive',
        });
      } else if (error.response?.status === 415) {
        toast({
          title: 'Invalid File Type',
          description: 'Please ensure all files are in PDF format.',
          variant: 'destructive',
        });
      } else if (error.response?.status === 401) {
        toast({
          title: 'Authentication Error',
          description: 'Please sign in again to continue.',
          variant: 'destructive',
        });
      } else {
        toast({
          title: 'Upload Failed',
          description:
            'An error occurred while uploading your files. Please try again.',
          variant: 'destructive',
        });
      }
    } finally {
      setUploading(false);
    }
  };

  const handleAuditFileSelect = (selectedFiles: File[]) => {
    setFiles(selectedFiles);
    if (selectedFiles.length > 0) {
      setAuditFormHidden(true);
    }
  };

  const handleQuestionFileSelect = (file: File | null) => {
    setQuestionFile(file);
    if (file) {
      setQuestionFormHidden(true);
    }
  };

  return (
    <Card className='border-none'>
      <CardContent className='pt-6'>
        {!auditFormHidden && (
          <FileUpload
            label='Upload Sources Files'
            files={files}
            setFiles={(newFiles: File[] | ((prevState: File[]) => File[])) => {
              if (Array.isArray(newFiles)) {
                handleAuditFileSelect(newFiles);
              } else {
                setFiles(newFiles);
              }
            }}
            disabled={uploading || reportStatus === 'processing'}
          />
        )}
        {auditFormHidden && (
          <div className='flex items-center justify-between mb-4'>
            <h3 className='text-sm font-medium text-primary'>
              Sources Files selected!
            </h3>
            <Button
              variant='secondary'
              onClick={() => setAuditFormHidden(false)}
            >
              Change Selection
            </Button>
          </div>
        )}

        {!questionFormHidden && (
          <FileUpload
            label='Upload Questions'
            files={questionFile ? [questionFile] : []}
            setFiles={(newFiles: File[] | ((prevState: File[]) => File[])) => {
              if (Array.isArray(newFiles) && newFiles.length > 0) {
                handleQuestionFileSelect(newFiles[0]);
              } else {
                setQuestionFile(null);
              }
            }}
            disabled={uploading || reportStatus === 'processing'}
          />
        )}
        {questionFormHidden && (
          <div className='flex items-center justify-between mb-4'>
            <h3 className='text-sm font-medium text-primary'>
              Question File selected!
            </h3>
            <Button
              variant='secondary'
              onClick={() => setQuestionFormHidden(false)}
            >
              Change Selection
            </Button>
          </div>
        )}
      </CardContent>

      <CardFooter className='flex justify-end bg-secondary/10 pt-4'>
        <Button
          onClick={handleUpload}
          disabled={uploading || files.length === 0 || !questionFile}
        >
          {uploading ? (
            <>
              <Loader2 className='mr-2 h-4 w-4 animate-spin' />
              Uploading...
            </>
          ) : (
            <>
              <Upload className='mr-2 h-4 w-4' />
              Upload Files
            </>
          )}
        </Button>
      </CardFooter>
    </Card>
  );
}
