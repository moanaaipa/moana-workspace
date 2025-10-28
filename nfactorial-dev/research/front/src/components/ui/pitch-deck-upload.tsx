'use client';

import * as React from 'react';
import { X, FileText, Upload, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardFooter } from '@/components/ui/card';
import backendApiInstance from '@/services';
import { useState } from 'react';
import { useAuth } from '@clerk/nextjs';
import { cn, truncateFileName } from '@/lib/utils';

interface FileComponentProps {
  files: File[];
  onRemove: () => void;
}

const FileComponent: React.FC<FileComponentProps> = ({ files, onRemove }) => {
  const maxWidth = 128;
  const truncatedName = truncateFileName(
    files[0].name,
    maxWidth,
    maxWidth - 44
  );

  return (
    <div className='flex items-center gap-2 bg-secondary/80 px-3 py-1.5 rounded-full w-fit'>
      <div className='h-4 w-4 flex items-center justify-center flex-shrink-0'>
        <FileText className='h-4 w-4 text-yellow-400' />
      </div>
      <span
        className='text-sm text-foreground/80 truncate'
        style={{ maxWidth: `${maxWidth - 44}px` }}
        title={files[0].name}
      >
        {truncatedName}
      </span>
    </div>
  );
};

interface UploadFormProps {
  files: File[];
  setFiles: React.Dispatch<React.SetStateAction<File[]>>;
  reportStatus: string | null | undefined;
  setReportStatus: React.Dispatch<React.SetStateAction<string | null>>;
}

export default function UploadReportForm({
  files,
  setFiles,
  reportStatus,
  setReportStatus,
}: UploadFormProps) {
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const { getToken } = useAuth();
  const fileInputRef = React.useRef<HTMLInputElement>(null);

  // useEffect(() => { handleUpload(files) }, [files])

  const handleUpload = async (files_list: File[]) => {
    if (!files_list.length) return;
    setUploading(true);
    setReportStatus('uploading');

    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      const fileBatchSize = 2;
      let completedUploads = 0;

      for (let i = 0; i < files_list.length; i += fileBatchSize) {
        const currentBatch = files_list.slice(i, i + fileBatchSize);
        const batchPromises = currentBatch.map((file) => {
          const fileFormData = new FormData();
          fileFormData.append('files', file);

          return backendApiInstance.post(
            '/api/upload_pitch_deck',
            fileFormData,
            {
              headers: {
                'Content-Type': 'multipart/form-data',
                Authorization: `Bearer ${token}`,
              },
            }
          );
        });

        await Promise.all(batchPromises);
        completedUploads += currentBatch.length;
      }
      setReportStatus('processing');
      setFiles([]);
    } catch (error) {
      setReportStatus('error');
      console.error('Error uploading files:', error);
    } finally {
      setUploading(false);
    }
  };

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (event.target.files && event.target.files.length > 0) {
      handleUpload([event.target.files[0]]);
      setFiles([event.target.files[0]]);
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
      handleUpload(pdfFiles);
    } else {
      console.error('Only PDF files are allowed.');
    }
  };

  return (
    <Card className='border-none'>
      <CardContent className='pt-6'>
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
              Drop your pitch deck here
            </h3>
            <p className='text-sm text-muted-foreground mb-4'>
              or click to select a pdf file
            </p>
            <Button
              variant='secondary'
              onClick={() => fileInputRef.current?.click()}
              disabled={
                reportStatus === 'uploading' || reportStatus === 'processing'
              }
            >
              Choose File
            </Button>
            <input
              ref={fileInputRef}
              type='file'
              onChange={handleFileChange}
              accept='.pdf'
              className='hidden'
            />
          </div>
        </div>

        {files.length > 0 && (
          <div className='mt-6 space-y-3'>
            <div className='flex items-center justify-between'>
              <h2 className='text-sm font-medium text-muted-foreground'>
                Files to upload ({files.length})
              </h2>
            </div>
            <div className='flex flex-wrap gap-2 max-h-[10rem] overflow-y-auto p-2 rounded-md bg-secondary/30'>
              {files.map((file, index) => (
                <FileComponent
                  key={index}
                  files={files}
                  onRemove={() => setFiles(files.filter((_, i) => i !== index))}
                />
              ))}
            </div>
          </div>
        )}
      </CardContent>

      {/*{files.length > 0 && (*/}
      {/*  <CardFooter className='flex justify-end border-t bg-secondary/10 pt-4'>*/}
      {/*    /!*<Button*!/*/}
      {/*    /!*  onClick={handleUpload}*!/*/}
      {/*    /!*  disabled={files.length === 0 || uploading}*!/*/}
      {/*    /!*>*!/*/}
      {/*    /!*  {uploading ? (*!/*/}
      {/*    /!*    <>*!/*/}
      {/*    /!*      <Loader2 className='mr-2 h-4 w-4 animate-spin' />*!/*/}
      {/*    /!*      Uploading...*!/*/}
      {/*    /!*    </>*!/*/}
      {/*    /!*  ) : (*!/*/}
      {/*    /!*    <>*!/*/}
      {/*    /!*      <Upload className='mr-2 h-4 w-4' />*!/*/}
      {/*    /!*      Upload Files*!/*/}
      {/*    /!*    </>*!/*/}
      {/*    /!*  )}*!/*/}
      {/*    /!*</Button>*!/*/}
      {/*  </CardFooter>*/}
      {/*)}*/}
    </Card>
  );
}
