'use client';
import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '@clerk/nextjs';
import Header from '@/components/main-header';
import FileUpload from '@/components/ui/excel-upload';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import ProcessingStatus from '@/components/processing-status';
import CallHistory from '@/components/call-history';
import { Loader2 } from 'lucide-react';

const CallsPage = () => {
  const { getToken, isLoaded: isAuthLoaded } = useAuth();
  const [files, setFiles] = useState<File[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [eta, setEta] = useState<string | null>(null);
  const [reportId, setReportId] = useState<string | null>(null);
  const [checkDownloads, setCheckDownloads] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isStatusVisible, setIsStatusVisible] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);

  const resetState = useCallback(() => {
    setFiles([]);
    setEta(null);
    setReportId(null);
    setStatusMessage(null);
    setIsStatusVisible(false);
    setCheckDownloads(false);
    setError(null);
    setUploadProgress(0);
    setIsUploading(false);
  }, []);

  const handleSubmit = useCallback(
    async (uploadFiles: File[]) => {
      if (!isAuthLoaded) {
        toast({
          title: 'Please wait',
          description: 'Authentication is still loading',
          variant: 'destructive',
        });
        return;
      }

      try {
        const token = await getToken({ template: 'base' });
        if (!token) {
          throw new Error('Authentication token is required.');
        }

        setIsUploading(true);
        setUploadProgress(0);
        setIsStatusVisible(true);

        const formData = new FormData();
        uploadFiles.forEach((file) => {
          formData.append('files', file);
        });

        const response = await backendApiInstance.post(
          '/api/calls/upload',
          formData,
          {
            headers: {
              'Content-Type': 'multipart/form-data',
              Authorization: `Bearer ${token}`,
            },
            onUploadProgress: (progressEvent) => {
              const progress =
                (progressEvent.loaded / (progressEvent.total ?? 0)) * 100;
              setUploadProgress(progress);
            },
          }
        );

        if (response.data.status !== 'ok') {
          throw new Error('Upload failed');
        }

        setUploadProgress(100);

        // Добавляем небольшую задержку перед скрытием статуса
        setTimeout(() => {
          setIsStatusVisible(false);
          setIsUploading(false);
          setFiles([]);
          setUploadProgress(0);
        }, 1500); // 1.5 секунды для показа "Upload complete"

        setReportId(response.data.report_id);
        setEta(response.data.eta);
        setStatusMessage('Processing started');
      } catch (error: any) {
        console.error('Upload error:', error);
        setIsStatusVisible(false);
        setIsUploading(false);
        setError(error.message || 'Upload failed. Please try again later.');
        toast({
          title: 'Upload Failed',
          description: error.message || 'Please try again later',
          variant: 'destructive',
        });
        throw error;
      }
    },
    [getToken, isAuthLoaded]
  );

  const handleDownloadReport = useCallback(async () => {
    if (!isAuthLoaded) return;

    try {
      const token = await getToken({ template: 'base' });
      if (!token) throw new Error('Authentication token is required.');

      const downloadResponse = await backendApiInstance.post(
        '/api/calls/download',
        { report_id: reportId },
        {
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob',
        }
      );

      if (downloadResponse.status === 404) {
        toast({
          title: 'Not found',
          description:
            'Check your Downloads folder. You might already have it.',
        });
        setIsProcessing(false);
        return;
      }

      const blob = new Blob([downloadResponse.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'report.xlsx';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      setCheckDownloads(true);
      setIsProcessing(false);
      toast({
        title: 'Analysis Complete',
        description: 'Check your Downloads folder for the report',
      });
    } catch (error) {
      setIsProcessing(false);
      setStatusMessage('Unable to download your report. Please try again.');
      setError('Unable to download your report. Please try again.');
      toast({
        title: 'Download Failed',
        description: 'Unable to download your report. Please try again.',
        variant: 'destructive',
      });
    }
  }, [getToken, reportId, isAuthLoaded]);

  const getStatus = useCallback(async () => {
    if (!reportId || !isAuthLoaded) return false;

    try {
      const token = await getToken({ template: 'base' });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.get(
        `/api/calls/status/${reportId}`,
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      if (response.data.status) {
        setStatusMessage(response.data.status);
      }

      if (response.data.status === 'Report ready for download') {
        await handleDownloadReport();
        return false;
      }

      return true;
    } catch (error) {
      console.error('Error checking status:', error);
      toast({
        title: 'Status Check Failed',
        description: 'Please try again later',
        variant: 'destructive',
      });
      return false;
    }
  }, [reportId, getToken, handleDownloadReport, isAuthLoaded]);

  useEffect(() => {
    if (checkDownloads && files.length > 0) {
      const autoResetTimer = setTimeout(() => {
        resetState();
      }, files.length * 60000);

      return () => clearTimeout(autoResetTimer);
    }
  }, [checkDownloads, files, resetState]);

  if (!isAuthLoaded) {
    return (
      <div className='min-h-screen flex flex-col items-center justify-center'>
        <Loader2 className='h-8 w-8 animate-spin text-muted-foreground' />
        <p className='mt-2 text-muted-foreground'>Loading...</p>
      </div>
    );
  }

  return (
    <div className='min-h-screen flex flex-col flex-grow overflow-hidden'>
      <Header title='Calls Analyzer' />
      <main className='flex flex-grow flex-col items-center overflow-auto bg-background h-[90vh] p-4 w-full'>
        <div className='container space-y-6 max-w-4xl flex flex-col items-center'>
          {!isProcessing && !checkDownloads && (
            <div className='flex flex-col items-center gap-4 w-full'>
              <p className='text-muted-foreground text-center'>
                Upload audio or video files for analysis
              </p>
              <FileUpload
                files={files}
                setFiles={setFiles}
                onSubmit={handleSubmit}
                isProcessing={isProcessing}
              />
            </div>
          )}
          <ProcessingStatus
            isVisible={isStatusVisible}
            fileName={files[0]?.name}
            fileType={files[0]?.type}
            checkDownloads={checkDownloads}
            onReset={resetState}
            error={error}
            uploadProgress={uploadProgress}
            isUploading={isUploading}
          />
          <CallHistory />
        </div>
      </main>
    </div>
  );
};

export default CallsPage;
