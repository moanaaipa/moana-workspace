import React, { useState, useEffect } from 'react';
import { useAuth } from '@clerk/nextjs';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Download,
  ExternalLink,
  BarChart2,
  ChevronLeft,
  ChevronRight,
  Loader2,
} from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import backendApiInstance from '@/services';
import CallDetails from './call-details';

interface CallRecord {
  id: string;
  status: string;
  created_at: string;
  filename: string;
  scores: {
    total: number;
    max_possible: number;
    details: Record<string, string | null>;
  };
}

interface PaginatedResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  calls: CallRecord[];
}

const PAGE_SIZE = 10;

const statusConfig: Record<string, { color: string; label: string }> = {
  'Report ready for download': { color: 'bg-green-500', label: 'Completed' },
  'Processing started': { color: 'bg-blue-500', label: 'Processing' },
  'Queued for processing': { color: 'bg-yellow-500', label: 'Queued' },
  Failed: { color: 'bg-red-500', label: 'Failed' },
};

const formatDate = (dateString: string) => {
  return new Intl.DateTimeFormat('default', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(dateString));
};

const CallHistory: React.FC = () => {
  const [calls, setCalls] = useState<CallRecord[]>([]);
  const [selectedCallId, setSelectedCallId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const { getToken } = useAuth();
  const { toast } = useToast();

  const handleDownloadAll = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      // Получаем идентификаторы всех отчетов со статусом "Report ready for download"
      const readyCallIds = calls
        .filter((call) => call.status === 'Report ready for download')
        .map((call) => call.id);

      // Проверяем, есть ли готовые отчеты
      if (readyCallIds.length === 0) {
        toast({
          title: 'No Reports Available',
          description: 'There are no completed reports to download',
          variant: 'destructive',
        });
        return;
      }

      const response = await backendApiInstance.post(
        '/api/calls/download-all',
        { report_ids: readyCallIds }, // Передаем список ID отчетов
        {
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob',
        }
      );

      const blob = new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;

      const contentDisposition = response.headers['content-disposition'];
      const filename = contentDisposition
        ? contentDisposition.split('filename=')[1]?.replace(/"/g, '') ||
          'all_reports.xlsx'
        : 'all_reports.xlsx';

      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      toast({
        title: 'Download Started',
        description: 'All reports are being downloaded',
      });
    } catch (error) {
      console.error('Download error:', error);
      toast({
        title: 'Download Failed',
        description:
          (error as any).response?.data?.detail || 'Unable to download reports',
        variant: 'destructive',
      });
    }
  };

  const fetchCalls = async (page: number) => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.get<PaginatedResponse>(
        `/api/calls/history?page=${page}&page_size=${PAGE_SIZE}`,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      setCalls(response.data.calls);
      setTotalPages(response.data.total_pages);
    } catch (error) {
      console.error('Error fetching calls:', error);
      toast({
        title: 'Failed to load calls',
        description: 'Please try again later',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchCalls(currentPage);
    // Set up polling for status updates, but only for the current page
    const interval = setInterval(() => fetchCalls(currentPage), 10000);
    return () => clearInterval(interval);
  }, [currentPage, getToken]);

  const handlePageChange = (newPage: number) => {
    setCurrentPage(newPage);
    setIsLoading(true);
  };

  const handleDownload = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');

      const response = await backendApiInstance.post(
        '/api/calls/download',
        { report_id: id },
        {
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob',
        }
      );

      const blob = new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `call-analysis-${id}.xlsx`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      toast({
        title: 'Download Started',
        description: 'Check your downloads folder',
      });
    } catch (error) {
      toast({
        title: 'Download Failed',
        description: 'Unable to download report',
        variant: 'destructive',
      });
    }
  };

  if (selectedCallId) {
    return (
      <CallDetails
        id={selectedCallId}
        onBack={() => setSelectedCallId(null)}
      />
    );
  }

  if (isLoading) {
    return (
      <div className='w-full mt-8 flex justify-center'>
        <Loader2 className='h-8 w-8 animate-spin text-muted-foreground' />
      </div>
    );
  }

  if (calls.length === 0) {
    return (
      <div className='w-full mt-8 text-center'>
        <p className='text-muted-foreground'>
          You have no calls, upload a call to view your calls
        </p>
      </div>
    );
  }

  return (
    <div className='w-full mt-8'>
      <div className='flex mb-4 items-center justify-between'>
        <h2 className='text-xl font-semibold'>Recent Calls</h2>
        <Button
          variant='outline'
          size='sm'
          onClick={handleDownloadAll}
          className='flex items-center gap-2'
          title='Download all reports'
        >
          <Download className='h-4 w-4' />
          <span>Download All</span>
        </Button>
      </div>

      <div className='border rounded-lg'>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Date</TableHead>
              <TableHead>File</TableHead>
              <TableHead>Score</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className='text-right'>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {calls.map((call) => (
              <TableRow
                key={call.id}
                className='cursor-pointer hover:bg-muted/50'
                onClick={() => setSelectedCallId(call.id)}
              >
                <TableCell className='whitespace-nowrap'>
                  {formatDate(call.created_at)}
                </TableCell>
                <TableCell className='max-w-[200px] truncate'>
                  <div className='flex items-center gap-2'>
                    {call.filename}
                    <ExternalLink className='h-4 w-4 text-muted-foreground' />
                  </div>
                </TableCell>
                <TableCell>
                  {call.scores.total !== undefined && (
                    <div className='flex items-center gap-2'>
                      <BarChart2 className='h-4 w-4 text-muted-foreground' />
                      <span>
                        {call.scores.total}/{call.scores.max_possible}
                      </span>
                    </div>
                  )}
                </TableCell>
                <TableCell>
                  <Badge
                    variant='secondary'
                    className={`${
                      statusConfig[call.status as keyof typeof statusConfig]
                        ?.color || 'bg-gray-500'
                    } text-white`}
                  >
                    {statusConfig[call.status as keyof typeof statusConfig]
                      ?.label || call.status}
                  </Badge>
                </TableCell>
                <TableCell className='text-right'>
                  <div className='flex justify-end gap-2'>
                    {call.status === 'Report ready for download' && (
                      <Button
                        variant='ghost'
                        size='sm'
                        onClick={(e) => handleDownload(call.id, e)}
                        title='Download report'
                      >
                        <Download className='h-4 w-4' />
                      </Button>
                    )}
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {/* Pagination */}
      <div className='flex justify-center items-center gap-2 mt-4'>
        <Button
          variant='outline'
          size='sm'
          onClick={() => handlePageChange(currentPage - 1)}
          disabled={currentPage === 1}
        >
          <ChevronLeft className='h-4 w-4' />
        </Button>
        <span className='text-sm text-muted-foreground'>
          Page {currentPage} of {totalPages}
        </span>
        <Button
          variant='outline'
          size='sm'
          onClick={() => handlePageChange(currentPage + 1)}
          disabled={currentPage === totalPages}
        >
          <ChevronRight className='h-4 w-4' />
        </Button>
      </div>
    </div>
  );
};

export default CallHistory;
