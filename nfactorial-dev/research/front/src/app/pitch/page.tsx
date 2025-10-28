'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import Header from '@/components/main-header';
import UploadReportForm from '@/components/ui/pitch-deck-upload';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Loader2 } from 'lucide-react';

const PitchDeckAnalysisPage = () => {
  const [files, setFiles] = useState<File[]>([]);
  const [reportStatus, setReportStatus] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [shouldPoll, setShouldPoll] = useState(false);
  const { getToken } = useAuth();

  const fetchReportStatus = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.get('/api/check_report', {
        headers: { Authorization: `Bearer ${token}` },
      });

      const status = response.data.status;
      if (reportStatus === 'uploading' && status === 'no') {
        setReportStatus('uploading');
      } else {
        setReportStatus(status);
      }
    } catch (error: any) {
      console.error('Error fetching report status:', error.message);
      setShouldPoll(true);
      setReportStatus('error');
      toast({
        title: 'Error checking status',
        description: 'Please try again later',
        variant: 'destructive',
      });
    }
  };

  const handleDownloadReport = async () => {
    setIsLoading(true);
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const downloadResponse = await backendApiInstance.get(
        '/api/download_report',
        {
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob',
        }
      );

      const blob = new Blob([downloadResponse.data], {
        type: 'application/octet-stream',
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'pitch-analysis.pdf';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      await backendApiInstance.get('/api/delete_report', {
        headers: { Authorization: `Bearer ${token}` },
      });

      toast({
        title: 'Analysis Complete',
        description: 'Your pitch deck analysis has been downloaded',
      });

      setReportStatus(null);
      setShouldPoll(false);
    } catch (error: any) {
      toast({
        title: 'Download Failed',
        description: 'Unable to download your analysis. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    setShouldPoll(true);
    if (files.length > 0) {
      setReportStatus('uploading');
    }
  }, [files]);

  useEffect(() => {
    if (!shouldPoll) return;
    fetchReportStatus();
    const intervalId = setInterval(fetchReportStatus, 15000);
    return () => {
      clearInterval(intervalId);
    };
  }, [shouldPoll]);

  return (
    <div className='min-h-screen flex flex-col flex-grow overflow-hidden'>
      <Header title='AI Pitch Deck Analysis' />
      <main className='flex-grow overflow-auto p-2 sm:p-4 bg-background flex justify-center items-center'>
        <Card>
          <CardContent className='space-y-4'>
            <UploadReportForm
              files={files}
              setFiles={setFiles}
              reportStatus={reportStatus}
              setReportStatus={setReportStatus}
            />
            {reportStatus && reportStatus !== 'no' && (
              <Card>
                <CardContent className='py-6'>
                  {reportStatus === 'finished' ? (
                    <div className='flex flex-col items-center'>
                      <Button
                        onClick={handleDownloadReport}
                        disabled={isLoading}
                        size='lg'
                        className='w-full'
                      >
                        {isLoading ? (
                          <>
                            <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                            Generating Investment Memo File...
                          </>
                        ) : (
                          'Download Investment Memo'
                        )}
                      </Button>
                      {/* Note added below the download button */}
                      {/*<p className='text-sm text-muted-foreground mt-2 text-center'>*/}
                      {/*  Please note: Downloading this file*/}
                      {/*</p>*/}
                      {/*<p className='text-sm text-muted-foreground mt-2 text-center'>*/}
                      {/*  will immediately delete it from our system.*/}
                      {/*</p>*/}
                    </div>
                  ) : reportStatus === 'processing' ? (
                    <div className='text-center'>
                      <Loader2 className='h-6 w-6 animate-spin mx-auto mb-2' />
                      <p className='text-muted-foreground'>
                        Analyzing your pitch deck...
                      </p>
                      <p className='text-muted-foreground'>
                        Once it is finished, generated investment memo will be
                        sent to your email.
                      </p>
                      <p className='text-muted-foreground'>
                        Сheck the Spam folder. Usually it takes about 5 minutes.
                      </p>
                    </div>
                  ) : reportStatus === 'uploading' ? (
                    <div className='text-center'>
                      <Loader2 className='h-6 w-6 animate-spin mx-auto mb-2' />
                      <p className='text-muted-foreground'>
                        Uploading your pitch deck...
                      </p>
                    </div>
                  ) : (
                    <div className='text-center text-muted-foreground'>
                      <p>Something went wrong.</p>
                      <p className='text-sm mt-1'>
                        Please upload your pitch deck again.
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
};

export default PitchDeckAnalysisPage;
