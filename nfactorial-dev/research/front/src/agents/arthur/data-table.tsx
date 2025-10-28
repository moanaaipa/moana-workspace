'use client';
import React, { useState } from 'react';
import {
  flexRender,
  getCoreRowModel,
  useReactTable,
  ColumnDef,
  FilterFn,
  getFilteredRowModel,
  Column,
  ColumnFiltersState,
  getSortedRowModel,
} from '@tanstack/react-table';

import { ChevronDown, ChevronUp, Filter, X } from 'lucide-react';
import { Source } from '@/services/agents';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectTrigger,
  SelectValue,
  SelectContent,
  SelectItem,
} from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { useVirtualizer } from '@tanstack/react-virtual';

export interface FilterValue {
  type:
    | 'equals'
    | 'contains'
    | 'startsWith'
    | 'endsWith'
    | 'greaterThan'
    | 'lessThan';
  value: string;
}

const FilterDialog: React.FC<{
  columnId: string;
  onApply: (newFilters: FilterValue[]) => void;
  filterValue?: FilterValue[];
  onUpdateFilters: (columnId: string, newFilters: FilterValue[]) => void;
}> = ({ columnId, onApply, filterValue = [], onUpdateFilters }) => {
  const [filters, setFilters] = useState<FilterValue[]>(filterValue);
  const [type, setType] = useState<FilterValue['type']>('equals');
  const [value, setValue] = useState('');

  const addFilter = () => {
    const newFilter = { type, value };
    const updatedFilters = [...filters, newFilter];
    setFilters(updatedFilters);
    setValue('');
    setType('equals');
    onUpdateFilters(columnId, updatedFilters);
  };

  const removeFilter = (index: number) => {
    const updatedFilters = filters.filter((_, i) => i !== index);
    setFilters(updatedFilters);
    onUpdateFilters(columnId, updatedFilters);
  };

  const resetFilters = () => {
    setFilters([]);
    onUpdateFilters(columnId, []);
  };

  const applyFilters = () => {
    onApply(filters);
  };

  return (
    <DialogContent className='sm:max-w-[425px]'>
      <DialogHeader>
        <DialogTitle>Filter: {columnId}</DialogTitle>
      </DialogHeader>
      <div className='grid gap-4 py-4'>
        {/* Current Filters */}
        <div className='grid gap-2'>
          <Label>Current Filters</Label>
          {filters.length > 0 ? (
            filters.map((filter, index) => (
              <div
                key={index}
                className='flex items-center gap-2 p-2 bg-muted rounded'
              >
                <span className='text-sm'>{filter.type}</span>
                <span className='text-sm'>&quot;{filter.value}&quot;</span>
                <button
                  onClick={() => removeFilter(index)}
                  className='text-muted hover:text-danger'
                >
                  <X size={12} />
                </button>
              </div>
            ))
          ) : (
            <span className='text-sm text-muted'>No filters applied</span>
          )}
        </div>

        {/* Add New Filter */}
        <div className='grid gap-2'>
          <Label>Condition</Label>
          <Select
            onValueChange={(val: FilterValue['type']) => setType(val)}
            value={type}
          >
            <SelectTrigger>
              <SelectValue placeholder='Select condition' />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value='equals'>Equals</SelectItem>
              <SelectItem value='contains'>Contains</SelectItem>
              <SelectItem value='startsWith'>Starts with</SelectItem>
              <SelectItem value='endsWith'>Ends with</SelectItem>
              <SelectItem value='greaterThan'>Greater than</SelectItem>
              <SelectItem value='lessThan'>Less than</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div className='grid gap-2'>
          <Label>Value</Label>
          <Input
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder='Filter value...'
          />
        </div>
        <Button
          onClick={addFilter}
          disabled={!value}
          variant='secondary'
        >
          Add Filter
        </Button>
      </div>

      {/* Footer Actions */}
      <div className='flex justify-end gap-2'>
        <Button
          variant='outline'
          onClick={resetFilters}
        >
          Reset All
        </Button>
        <Button
          onClick={applyFilters}
          disabled={filters.length === 0}
        >
          Apply Filters
        </Button>
      </div>
    </DialogContent>
  );
};

interface ColumnHeaderProps {
  title: string;
  column: Column<any, unknown>;
  filterValue?: FilterValue[];
  onUpdateFilters: (columnId: string, newFilters: FilterValue[]) => void;
}

const ColumnHeader: React.FC<ColumnHeaderProps> = ({
  column,
  title,
  filterValue = [],
  onUpdateFilters,
}) => {
  const [open, setOpen] = useState(false);

  const applyFilter = (newFilters: FilterValue[]) => {
    onUpdateFilters(column.id, newFilters);
    setOpen(false);
  };

  const isFiltered = Boolean(filterValue && filterValue.length > 0);
  const sortDirection = column.getIsSorted();
  const headerTitle = title
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (char) => char.toUpperCase());

  return (
    <div className='flex items-center gap-2'>
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              onClick={column.getToggleSortingHandler()}
              variant={'ghost'}
              className='flex items-center gap-1'
            >
              <span>{headerTitle}</span>
              {sortDirection === 'asc' && <ChevronUp size={12} />}
              {sortDirection === 'desc' && <ChevronDown size={12} />}
            </Button>
          </TooltipTrigger>
          <TooltipContent
            className='z-50'
            style={{ position: 'absolute' }}
          >
            <p>Sort by {headerTitle}</p>
          </TooltipContent>
        </Tooltip>

        <Dialog
          open={open}
          onOpenChange={setOpen}
        >
          <Tooltip>
            <TooltipTrigger asChild>
              <DialogTrigger asChild>
                <Button
                  variant='ghost'
                  size='sm'
                  className={`h-8 w-8 p-0 ${
                    isFiltered ? 'bg-primary text-white' : 'hover:bg-muted'
                  }`}
                >
                  <Filter className='h-4 w-4' />
                </Button>
              </DialogTrigger>
            </TooltipTrigger>
            <TooltipContent>
              <p>Filter</p>
            </TooltipContent>
          </Tooltip>
          <FilterDialog
            columnId={column.id}
            onApply={applyFilter}
            onUpdateFilters={onUpdateFilters}
            filterValue={filterValue}
          />
        </Dialog>
      </TooltipProvider>
    </div>
  );
};

const filterFn: FilterFn<any> = (row, columnId, filterValue) => {
  if (!filterValue || filterValue.length === 0) return true;

  return (filterValue as FilterValue[]).every((f) => {
    const rowVal = String(row.getValue(columnId) ?? '').toLowerCase();
    const filterVal = String(f.value ?? '').toLowerCase();

    switch (f.type) {
      case 'equals':
        return rowVal === filterVal;
      case 'contains':
        return rowVal.includes(filterVal);
      case 'startsWith':
        return rowVal.startsWith(filterVal);
      case 'endsWith':
        return rowVal.endsWith(filterVal);
      case 'greaterThan':
        return Number(rowVal) > Number(filterVal);
      case 'lessThan':
        return Number(rowVal) < Number(filterVal);
      default:
        return true;
    }
  });
};

interface DataTableProps {
  tableData: any;
  tableSettings: any;
  sources: Source[];
  filters: Record<string, FilterValue[]>;
  setFilters: React.Dispatch<
    React.SetStateAction<Record<string, FilterValue[]>>
  >;
  onFilteredCountChange?: (filtered: number, total: number) => void;
}

const DataTable: React.FC<DataTableProps> = ({
  tableData,
  tableSettings,
  sources,
  filters,
  setFilters,
  onFilteredCountChange,
}) => {
  const [sorting, setSorting] = useState<any[]>([]);
  const sourcesDict = sources.reduce((acc: any, source: any) => {
    acc[source.id] = source;
    return acc;
  }, {});

  const updateFilters = (columnId: string, newFilters: FilterValue[]) => {
    setFilters((prevFilters) => ({
      ...prevFilters,
      [columnId]: newFilters,
    }));
  };

  const universalSortingFn = (rowA: any, rowB: any, columnId: string) => {
    const a = rowA.getValue(columnId);
    const b = rowB.getValue(columnId);

    const aIsNumber = !isNaN(parseFloat(a));
    const bIsNumber = !isNaN(parseFloat(b));

    if (aIsNumber && bIsNumber) {
      return parseFloat(a) - parseFloat(b);
    } else {
      // Assume strings or fallback to string comparison
      const aStr = String(a ?? '').toLowerCase();
      const bStr = String(b ?? '').toLowerCase();
      return aStr.localeCompare(bStr);
    }
  };

  const columns = React.useMemo(() => {
    if (!tableData.length) return [];

    const allColumns: ColumnDef<any, unknown>[] = [
      {
        id: 'sources',
        header: ({ column }) => (
          <ColumnHeader
            column={column}
            title='Source'
            filterValue={filters['sources']}
            onUpdateFilters={updateFilters}
          />
        ),
        cell: (info) => {
          const source: Source | undefined =
            sourcesDict[info.row.original.source_id];
          let sourceName = 'Unknown';
          let sourceSubtitle = '';
          if (source) {
            const progress = Math.min(Math.max(source.progress, 0), 100);
            const isComplete = progress === 100;
            sourceName =
              source.type === 'WEBFILE'
                ? source.name.replace(/^https?:\/\//, '')
                : source.name;
            sourceSubtitle =
              source.type === 'WEBFILE'
                ? isComplete
                  ? ''
                  : `${progress}%`
                : isComplete
                  ? `${source.size}`
                  : `${progress}%`;
          }
          return (
            <div className='flex flex-col flex-1 min-w-0'>
              <div className='break-words'>{sourceName}</div>
              <div className='text-muted-foreground break-words'>
                {sourceSubtitle}
              </div>
            </div>
          );
        },
        size: 200,
      },
      ...tableSettings.schema
        .map((item: { name: string }) => item.name)
        .filter(
          (key: string) =>
            key !== 'source_id' && key !== 'source_type' && key !== '_metadata'
        )
        .map(
          (key: string): ColumnDef<any, unknown> => ({
            accessorKey: key,
            header: ({ column }) => (
              <ColumnHeader
                column={column}
                title={key.split(/(?=[A-Z])/).join(' ')}
                filterValue={filters[key]}
                onUpdateFilters={updateFilters}
              />
            ),
            cell: (info) => {
              if (info.getValue() === undefined) {
                return <span className='text-muted-foreground'>...</span>;
              }
              return (
                <p className='text-left w-full rounded px-1'>
                  {info.getValue() ? (
                    String(info.getValue())
                  ) : (
                    <span className='text-muted-foreground'>No data</span>
                  )}
                </p>
              );
            },
            size: tableSettings.widths[key],
            filterFn,
            sortingFn: universalSortingFn,
          })
        ),
    ];

    return allColumns;
  }, [tableData, sources, filters, tableSettings]);

  const columnFilters = React.useMemo<ColumnFiltersState>(() => {
    return Object.entries(filters).map(([id, value]) => ({
      id,
      value,
    }));
  }, [filters]);

  const table = useReactTable({
    data: tableData,
    columns,
    state: {
      sorting,
      columnFilters,
    },
    onSortingChange: setSorting,
    onColumnFiltersChange: (updater) => {
      const resolvedFilters =
        typeof updater === 'function' ? updater(columnFilters) : updater;

      const newFilterState: Record<string, FilterValue[]> = {};
      resolvedFilters.forEach((f) => {
        if (Array.isArray(f.value) && f.value.length > 0) {
          newFilterState[f.id] = f.value as FilterValue[];
        } else {
          newFilterState[f.id] = [];
        }
      });

      setFilters(newFilterState);
    },
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getSortedRowModel: getSortedRowModel(),
    enableSorting: true,
    columnResizeMode: 'onChange',
    enableColumnResizing: true,
    enableFilters: true,
  });

  const filteredRowCount = table.getFilteredRowModel().rows.length;
  const totalRowCount = tableData.length;

  const handleFilteredCountChange = React.useCallback(() => {
    onFilteredCountChange?.(filteredRowCount, totalRowCount);
  }, [filteredRowCount, totalRowCount, onFilteredCountChange]);

  React.useEffect(() => {
    handleFilteredCountChange();
  }, [handleFilteredCountChange]);

  // const emptyRows = Math.max(11 - tableData.length, 0);

  const { rows } = table.getRowModel();

  // The virtualizer needs to know the scrollable container element
  const tableContainerRef = React.useRef<HTMLDivElement>(null);

  const rowVirtualizer = useVirtualizer({
    count: rows.length,
    estimateSize: () => 80, // TODO: estimate row height for accurate scrollbar dragging
    getScrollElement: () => tableContainerRef.current,
    // measure dynamic row height, except in firefox because it measures table border height incorrectly
    measureElement:
      typeof window !== 'undefined' &&
      navigator.userAgent.indexOf('Firefox') === -1
        ? (element) => element?.getBoundingClientRect().height
        : undefined,
    overscan: 5,
  });

  return (
    <div className='relative h-full bg-background text-foreground'>
      <div
        className='absolute inset-0 overflow-auto scrollbar-thin scrollbar-track-background scrollbar-thumb-muted hover:scrollbar-thumb-muted/70'
        ref={tableContainerRef}
      >
        <table className='w-full border-collapse table-fixed'>
          <thead>
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id}>
                {headerGroup.headers.map((header, index) => (
                  <th
                    key={header.id}
                    className={`px-4 py-6 text-left text-xs font-bold bg-gray-800 uppercase tracking-wider border-r border-b border-border last:border-r-0 ${
                      index === 0 ? 'sticky left-0 z-20 bg-gray-800' : ''
                    } sticky top-0 z-10`}
                    style={{
                      width: `${header.getSize()}px`,
                      borderColor: 'rgba(255, 255, 255, 0.12)',
                    }}
                  >
                    {flexRender(
                      header.column.columnDef.header,
                      header.getContext()
                    )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody
            className='relative bg-[#121212] divide-y divide-border'
            style={{
              height: `${rowVirtualizer.getTotalSize()}px`, // tells scrollbar how big the table is
            }}
          >
            {rowVirtualizer.getVirtualItems().map((virtualRow) => {
              const row = rows[virtualRow.index];
              return (
                <tr
                  data-index={virtualRow.index} // needed for dynamic row height measurement
                  ref={(node) => rowVirtualizer.measureElement(node)} // measure dynamic row height
                  key={row.id}
                  className='flex absolute'
                  style={{
                    transform: `translateY(${virtualRow.start}px)`, //this should always be a `style` as it changes on scroll
                  }}
                >
                  {row.getVisibleCells().map((cell: any, index: any) => (
                    <td
                      key={cell.id}
                      className={`flex items-center px-4 py-5 text-sm text-gray-300 border-r border-border last:border-r-0 whitespace-normal truncate hover:bg-muted/50 transition-colors ${
                        index === 0 ? 'sticky left-0 z-10 bg-[#121212]' : ''
                      }`}
                      style={{
                        width: cell.column.getSize(),
                      }}
                    >
                      {flexRender(
                        cell.column.columnDef.cell,
                        cell.getContext()
                      )}
                    </td>
                  ))}
                </tr>
              );
            })}
            {/* {Array.from({ length: emptyRows }).map((_, rowIndex) => (
              <tr key={`empty-row-${rowIndex}`}>
                {columns.map((column, colIndex) => (
                  <td
                    key={`empty-cell-${colIndex}`}
                    className={`px-4 py-6 text-sm text-muted-foreground border-r border-border last:border-r-0 truncate ${
                      colIndex === 0 ? 'sticky left-0 z-10 bg-[#121212]' : ''
                    }`}
                    style={{
                      width: column.size,
                    }}
                  >
                    &nbsp;
                  </td>
                ))}
              </tr>
            ))} */}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default DataTable;
