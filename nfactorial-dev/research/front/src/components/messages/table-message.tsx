import React, { useState, FC } from 'react';
import { FileSpreadsheet } from 'lucide-react';
import backendApiInstance from '@/services';
import {
  useReactTable,
  getCoreRowModel,
  flexRender,
  getPaginationRowModel,
  getSortedRowModel,
  SortingState,
  ColumnDef,
} from '@tanstack/react-table';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Avatar, AvatarImage, AvatarFallback } from '@/components/ui/avatar';
import { MessageContainer } from './message-container';
import { useAuth } from '@clerk/nextjs';

// TypeScript interfaces
interface ColumnMetadata {
  width: number;
  original_name: string;
}

interface SheetInfo {
  data: Record<string, any>[];
  columns: {
    [key: string]: ColumnMetadata;
  };
}

interface SheetData {
  [key: string]: SheetInfo;
}

interface ApiResponse {
  status: string;
  message: string;
  data: SheetData;
}

interface ExportMessageProps {
  content: string;
  language: string;
  messageId?: string;
}

export const ExportMessage: FC<ExportMessageProps> = ({
  content,
  language,
  messageId,
}) => {
  const { getToken } = useAuth();
  const [isLoading, setIsLoading] = useState(false);
  const [previewData, setPreviewData] = useState<SheetData | null>(null);
  const [columns, setColumns] = useState<ColumnDef<any>[]>([]);
  const [sorting, setSorting] = useState<SortingState>([]);
  const [error, setError] = useState('');
  const [isPreviewOpen, setIsPreviewOpen] = useState(false);

  const fetchPreviewData = async () => {
    try {
      setIsLoading(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) return;

      const response = await backendApiInstance.get<ApiResponse>(
        `/api/agent/export-file/${content}/preview`,
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      if (response.status === 200 && response.data) {
        const result = response.data;
        if (result.status === 'success' && result.data) {
          setPreviewData(result.data);

          // Set columns based on first sheet
          const sheetNames = Object.keys(result.data);
          if (sheetNames.length > 0) {
            const firstSheet = sheetNames[0];
            const sheetInfo = result.data[firstSheet];

            if (sheetInfo.data?.length > 0) {
              const tableColumns: ColumnDef<any>[] = Object.entries(
                sheetInfo.columns
              ).map(([key, metadata]) => ({
                accessorKey: key,
                header: metadata.original_name,
                cell: (info: any) => info.getValue(),
                size: metadata.width,
              }));
              setColumns(tableColumns);
            }
          }
        }
      }
    } catch (err) {
      setError(
        language === 'ru'
          ? 'Ошибка загрузки предпросмотра файла. Пожалуйста, попробуйте скачать файл.'
          : 'Error loading file preview. Please try downloading the file.'
      );
      console.error('Error fetching preview data:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDownload = async () => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) return;

      const response = await backendApiInstance.get(
        `/api/agent/export-file/${content}/download`,
        {
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob',
        }
      );

      if (response.status !== 200) {
        throw new Error('Failed to download file');
      }

      const blob = new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });

      // Create a link element to trigger the download
      const link = document.createElement('a');
      const url = URL.createObjectURL(blob);
      link.href = url;
      link.download = 'fileName.xlsx';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Error downloading the file:', error);
    }
  };

  const togglePreview = () => {
    if (!isPreviewOpen && !previewData) {
      fetchPreviewData();
    }
    setIsPreviewOpen(!isPreviewOpen);
  };

  const table = useReactTable({
    data:
      previewData && Object.keys(previewData).length > 0
        ? previewData[Object.keys(previewData)[0]].data || []
        : [],
    columns,
    state: {
      sorting,
    },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    getSortedRowModel: getSortedRowModel(),
    initialState: {
      pagination: {
        pageSize: 10,
      },
    },
  });

  return (
    <div className='flex flex-col gap-3 mb-4'>
      <div className='flex items-start gap-3'>
        <Avatar className='w-8 h-8'>
          <AvatarImage
            src='/logo200.png'
            alt='AI Assistant'
          />
          <AvatarFallback>AI</AvatarFallback>
        </Avatar>
        <div className='flex-1 max-w-[80%]'>
          <MessageContainer
            content={content}
            messageId={messageId}
            language={language}
          >
            <p className='mb-3'>
              {language === 'ru'
                ? '📄 Ваш файл с данными, полученными из прошлого запроса готов для скачивания:'
                : '📄 Here is your file with the data selected from the database, ready for download:'}
            </p>
            <div className='flex flex-wrap gap-2'>
              <Button
                onClick={handleDownload}
                className='px-3 py-2 hover:bg-blue-700 rounded-md transition duration-200'
              >
                {language === 'ru' ? 'Скачать файл' : 'Download File'}
              </Button>
              <Button
                onClick={togglePreview}
                className='px-3 py-2 rounded-md transition duration-200'
              >
                <FileSpreadsheet className='mr-1 h-4 w-4' />
                {language === 'ru'
                  ? isPreviewOpen
                    ? 'Скрыть превью'
                    : 'Предпросмотр файла'
                  : isPreviewOpen
                    ? 'Hide Preview'
                    : 'Preview File'}
              </Button>
            </div>

            {isPreviewOpen && (
              <div className='mt-4 bg-gray-800'>
                <Card className='border shadow-sm bg-gray-800'>
                  <CardContent className='py-2'>
                    {isLoading ? (
                      <div className='text-center py-4'>
                        {language === 'ru'
                          ? 'Загрузка данных...'
                          : 'Loading data...'}
                      </div>
                    ) : error ? (
                      <Alert variant='destructive'>
                        <AlertDescription>{error}</AlertDescription>
                      </Alert>
                    ) : previewData && columns.length > 0 ? (
                      <div>
                        <div className='rounded-md border overflow-x-auto bg-gray-800'>
                          <Table className='bg-gray-800'>
                            <TableHeader>
                              {table.getHeaderGroups().map((headerGroup) => (
                                <TableRow key={headerGroup.id}>
                                  {headerGroup.headers.map((header) => (
                                    <TableHead key={header.id}>
                                      {header.isPlaceholder
                                        ? null
                                        : flexRender(
                                            header.column.columnDef.header,
                                            header.getContext()
                                          )}
                                    </TableHead>
                                  ))}
                                </TableRow>
                              ))}
                            </TableHeader>
                            <TableBody>
                              {table.getRowModel().rows?.length ? (
                                table.getRowModel().rows.map((row) => (
                                  <TableRow
                                    key={row.id}
                                    data-state={
                                      row.getIsSelected() && 'selected'
                                    }
                                  >
                                    {row.getVisibleCells().map((cell) => (
                                      <TableCell
                                        key={cell.id}
                                        style={{ width: cell.column.getSize() }}
                                      >
                                        {flexRender(
                                          cell.column.columnDef.cell,
                                          cell.getContext()
                                        )}
                                      </TableCell>
                                    ))}
                                  </TableRow>
                                ))
                              ) : (
                                <TableRow>
                                  <TableCell
                                    colSpan={columns.length}
                                    className='h-24 text-center'
                                  >
                                    {language === 'ru'
                                      ? 'Нет данных.'
                                      : 'No results.'}
                                  </TableCell>
                                </TableRow>
                              )}
                            </TableBody>
                          </Table>
                        </div>

                        <div className='flex items-center justify-end space-x-2 py-2 mt-2'>
                          <div className='flex-1 text-sm text-muted-foreground'>
                            {table.getFilteredRowModel().rows.length}{' '}
                            {language === 'ru' ? 'строк всего' : 'row(s) total'}
                          </div>
                          <div className='space-x-2'>
                            <Button
                              variant='outline'
                              size='sm'
                              onClick={() => table.previousPage()}
                              disabled={!table.getCanPreviousPage()}
                            >
                              {language === 'ru' ? 'Назад' : 'Previous'}
                            </Button>
                            <Button
                              variant='outline'
                              size='sm'
                              onClick={() => table.nextPage()}
                              disabled={!table.getCanNextPage()}
                            >
                              {language === 'ru' ? 'Далее' : 'Next'}
                            </Button>
                          </div>
                        </div>
                      </div>
                    ) : (
                      <div className='text-center py-4'>
                        {language === 'ru'
                          ? 'Не удалось загрузить данные для предпросмотра.'
                          : 'Failed to load preview data.'}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>
            )}
          </MessageContainer>
        </div>
      </div>
    </div>
  );
};

export default ExportMessage;
