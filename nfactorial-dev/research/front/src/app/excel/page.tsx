'use client';

import React, { useState } from 'react';
import {
  useReactTable,
  getCoreRowModel,
  flexRender,
  ColumnDef,
  getPaginationRowModel,
  getSortedRowModel,
  SortingState,
} from '@tanstack/react-table';
import { Upload, FileSpreadsheet, AlertCircle } from 'lucide-react';
import backendApiInstance from '@/services';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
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
import { Input } from '@/components/ui/input';

interface ColumnMetadata {
  width: number;
  original_name: string;
}

interface SheetInfo {
  data: any[];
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

const ExcelViewer = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [sheetData, setSheetData] = useState<SheetData>({});
  const [currentSheet, setCurrentSheet] = useState<string>('');
  const [columns, setColumns] = useState<ColumnDef<any>[]>([]);
  const [sorting, setSorting] = useState<SortingState>([]);
  const [error, setError] = useState<string>('');

  const createColumnsForSheet = (sheetName: string, sheetData: SheetData) => {
    const sheetInfo = sheetData[sheetName];
    if (sheetInfo?.data?.length > 0) {
      const tableColumns: ColumnDef<any>[] = Object.entries(
        sheetInfo.columns
      ).map(([key, metadata]) => ({
        accessorKey: key,
        header: metadata.original_name,
        cell: (info) => info.getValue(),
        size: metadata.width,
      }));
      setColumns(tableColumns);
    } else {
      setColumns([]);
    }
  };

  const handleSheetChange = (newSheet: string, newSheetData?: SheetData) => {
    if (newSheetData) {
      setSheetData(newSheetData);
    }
    setCurrentSheet(newSheet);
    createColumnsForSheet(newSheet, newSheetData || sheetData);
  };

  const handleFileUpload = async (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    try {
      setError('');
      setIsLoading(true);
      setSheetData({});
      setColumns([]);
      setCurrentSheet('');

      const file = event.target.files?.[0];
      if (!file) return;

      if (!file.name.match(/\.(xlsx|xls)$/)) {
        setError('Please upload a valid Excel file (.xlsx or .xls)');
        return;
      }

      const formData = new FormData();
      formData.append('file', file, file.name);

      const response = await backendApiInstance.post(
        '/api/recruiter/upload-excel',
        formData,
        {
          headers: {
            Accept: 'application/json',
          },
        }
      );

      if (response.status !== 200) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result: ApiResponse = response.data;

      if (result.status === 'success' && result.data) {
        setSheetData(result.data);
        const sheetNames = Object.keys(result.data);
        if (sheetNames.length > 0) {
          const firstSheet = sheetNames[0];
          const sheetInfo = result.data[firstSheet];
          handleSheetChange(firstSheet, result.data);
          if (sheetInfo.data?.length > 0) {
            console.log('sheetInfo', sheetInfo);
            const tableColumns: ColumnDef<any>[] = Object.entries(
              sheetInfo.columns
            ).map(([key, metadata]) => ({
              accessorKey: key,
              header: metadata.original_name,
              cell: (info) => info.getValue(),
              size: metadata.width,
            }));
            setColumns(tableColumns);
          }
        }
      }
    } catch (err) {
      setError('Error uploading file. Please try again.');
      console.error('Error uploading file:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const table = useReactTable({
    data: sheetData[currentSheet]?.data || [],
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
        pageSize: 30,
      },
    },
  });

  return (
    <div className='container mx-auto py-8'>
      <Card>
        <CardHeader>
          <CardTitle className='flex items-center gap-2'>
            <FileSpreadsheet className='h-6 w-6' />
            Excel File Viewer
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className='space-y-6'>
            <div className='flex items-center gap-4'>
              <div className='relative flex-1'>
                <Input
                  type='file'
                  accept='.xlsx,.xls'
                  onChange={handleFileUpload}
                  className='absolute inset-0 opacity-0 cursor-pointer'
                />
                <Button
                  className='w-full'
                  disabled={isLoading}
                >
                  <Upload className='mr-2 h-4 w-4' />
                  {isLoading ? 'Uploading...' : 'Upload Excel File'}
                </Button>
              </div>

              {Object.keys(sheetData).length > 0 && (
                <Select
                  value={currentSheet}
                  onValueChange={handleSheetChange}
                >
                  <SelectTrigger className='w-[200px]'>
                    <SelectValue placeholder='Select sheet' />
                  </SelectTrigger>
                  <SelectContent>
                    {Object.keys(sheetData).map((sheetName) => (
                      <SelectItem
                        key={sheetName}
                        value={sheetName}
                      >
                        {sheetName}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              )}
            </div>

            {error && (
              <Alert variant='destructive'>
                <AlertCircle className='h-4 w-4' />
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}

            {currentSheet && sheetData[currentSheet].data.length > 0 && (
              <div>
                <div className='rounded-md border'>
                  <Table>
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
                            data-state={row.getIsSelected() && 'selected'}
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
                            No results.
                          </TableCell>
                        </TableRow>
                      )}
                    </TableBody>
                  </Table>
                </div>

                <div className='flex items-center justify-end space-x-2 py-4'>
                  <div className='flex-1 text-sm text-muted-foreground'>
                    {table.getFilteredRowModel().rows.length} row(s) total
                  </div>
                  <div className='space-x-2 mt-5 p-4'>
                    <Button
                      variant='outline'
                      size='sm'
                      onClick={() => table.previousPage()}
                      disabled={!table.getCanPreviousPage()}
                    >
                      Previous
                    </Button>
                    <Button
                      variant='outline'
                      size='sm'
                      onClick={() => table.nextPage()}
                      disabled={!table.getCanNextPage()}
                    >
                      Next
                    </Button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default ExcelViewer;
