'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import Header from '@/components/main-header';
import UploadReportForm from '@/components/ui/audit-review-upload';
import { toast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from '@/components/ui/card';
import { Loader2 } from 'lucide-react';

const AuditReviewPage = () => {
  const [files, setFiles] = useState<File[]>([]);
  const [questionFile, setQuestionFile] = useState<File | null>(null);
  const [reportStatus, setReportStatus] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [shouldPoll, setShouldPoll] = useState(false);
  const { getToken } = useAuth();

  const fetchReportStatus = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.get('/api/check_audit', {
        headers: { Authorization: `Bearer ${token}` },
      });
      console.log(response.data.status);
      setReportStatus(response.data.status);
    } catch (error: any) {
      toast({
        title: 'Error Fetching Status',
        description: 'Unable to fetch the report status. Please try again.',
        variant: 'destructive',
      });
      setShouldPoll(false);
    }
  };

  const handleDownloadReport = async () => {
    setIsLoading(true);
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const downloadResponse = await backendApiInstance.get(
        '/api/download_audit',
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
      link.download = 'your-answers.pdf';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      await backendApiInstance.get('/api/delete_audit', {
        headers: { Authorization: `Bearer ${token}` },
      });

      toast({
        title: 'Download Complete',
        description: 'Your librarian response has been downloaded.',
      });

      setReportStatus(null);
      setShouldPoll(false);
    } catch (error: any) {
      toast({
        title: 'Download Failed',
        description: 'Unable to download librarian response. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    setShouldPoll(true);
    if (files.length > 0 && questionFile) {
      setReportStatus(null);
    }
  }, [files, questionFile]);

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
      <Header title='AI Librarian Insights' />
      <main className='w-full flex-grow overflow-auto p-2 sm:p-4 bg-background flex justify-center items-center'>
        <Card>
          <CardHeader className='items-center'>
            <div>Upload a list of questions and a knowledge base.</div>
            <div>Find answers to all questions using AI.</div>
          </CardHeader>
          <CardContent className='space-y-4'>
            <UploadReportForm
              files={files}
              setFiles={setFiles}
              questionFile={questionFile}
              setQuestionFile={setQuestionFile}
              reportStatus={reportStatus}
              setReportStatus={setReportStatus}
            />
            {reportStatus && reportStatus !== 'ready_to_review' && (
              <Card>
                <CardContent className='py-6'>
                  {reportStatus === 'ready_to_download' ? (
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
                            Downloading Libraria Report...
                          </>
                        ) : (
                          'Download Librarian Report'
                        )}
                      </Button>
                    </div>
                  ) : reportStatus === 'processing' ? (
                    <div className='text-center'>
                      <Loader2 className='h-6 w-6 animate-spin mx-auto mb-2' />
                      <p className='text-muted-foreground'>
                        Your audit report is being generated...
                      </p>
                      <p className='text-muted-foreground'>
                        Please wait. This may take a few minutes.
                      </p>
                    </div>
                  ) : (
                    <div className='text-center text-muted-foreground'>
                      <p>Something went wrong.</p>
                      <p className='text-sm mt-1'>
                        Please try uploading your files again.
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

export default AuditReviewPage;
