'use client';

import { Button } from '@/components/ui/button';
import { toast } from '@/hooks/use-toast';
import * as FileSaver from 'file-saver';
import * as XLSX from 'xlsx';
import { Source } from '@/services/agents';

interface DownloadTableButtonProps {
  tableData: any;
  tableSettings: any;
  sources: Source[];
}

export function DownloadTableButton({
  tableData,
  tableSettings,
  sources,
}: DownloadTableButtonProps) {
  const fileName = `report_${new Date().toISOString().split('T')[0]}_${new Date().toISOString().split('T')[1].split(':').slice(0, 2).join('-')}`;
  const fileType =
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;charset=UTF-8';
  const fileExtension = '.xlsx';

  const onDownload = async () => {
    if (!tableData || tableData.length === 0) {
      toast({
        variant: 'destructive',
        title: 'Error',
        description: 'Table is empty',
      });
      return;
    }

    const keys = [
      'source',
      ...tableSettings.schema
        .map((item: { name: string }) => item.name)
        .filter(
          (key: string) =>
            key !== 'source_id' && key !== 'source_type' && key !== '_metadata'
        ),
    ];
    const data = [
      keys,
      ...tableData.map((row: any) =>
        keys.map((key) => {
          if (key === 'source') {
            const source: Source | undefined = sources.find(
              (src) => src.id === row['source_id']
            );
            return source ? source.name : 'Unknown';
          }
          return row[key];
        })
      ),
    ];

    //Create a new Work Sheet using the data stored in an Array of Arrays.
    const workSheet = XLSX.utils.aoa_to_sheet(data);
    // Generate a Work Book containing the above sheet.
    const workBook = {
      Sheets: { data: workSheet, cols: [] },
      SheetNames: ['data'],
    };
    // Exporting the file with the desired name and extension.
    const excelBuffer = XLSX.write(workBook, {
      bookType: 'xlsx',
      type: 'array',
    });
    const fileData = new Blob([excelBuffer], { type: fileType });
    FileSaver.saveAs(fileData, fileName + fileExtension);
  };

  return (
    <Button
      variant='outline'
      className='w-full'
      onClick={onDownload}
    >
      Export
    </Button>
  );
}
