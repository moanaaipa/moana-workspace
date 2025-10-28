'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';

import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import { Progress } from '@/components/ui/progress';
import { Stepper, Step } from '@/components/ui/stepper';
import {
  AlertCircle,
  CheckCircle,
  Database,
  Table as TableIcon,
  Loader2,
} from 'lucide-react';
import backendApiInstance from '@/services';

// Types for schema data
interface ColumnSchema {
  name: string;
  type: string;
  nullable: boolean;
  isPrimaryKey: boolean;
  isForeignKey: boolean;
  description?: string;
}

interface TableSchema {
  name: string;
  columns: ColumnSchema[];
  rowCount: number;
  selected?: boolean;
}

interface SchemaResponse {
  success: boolean;
  tables?: TableSchema[];
  error?: string;
}

interface SchemaAnalysisState {
  tables: TableSchema[];
  loading: boolean;
  error: string | null;
  progress: number;
}

export default function SchemaAnalysisPage() {
  const router = useRouter();
  const [schemaState, setSchemaState] = useState<SchemaAnalysisState>({
    tables: [],
    loading: true,
    error: null,
    progress: 0,
  });
  const [selectedTables, setSelectedTables] = useState<string[]>([]);

  useEffect(() => {
    // Check if we have connection details
    const connectionDetails = localStorage.getItem('dbConnection');
    if (!connectionDetails) {
      router.push('/onboarding');
      return;
    }

    // Fetch schema information
    fetchSchemaInfo();
  }, [router]);

  async function fetchSchemaInfo() {
    try {
      // Simulate progress updates
      const progressInterval = setInterval(() => {
        setSchemaState((prev) => ({
          ...prev,
          progress: Math.min(prev.progress + 5, 95),
        }));
      }, 300);

      // Get the connection details
      const connectionDetails = JSON.parse(
        localStorage.getItem('dbConnection') || '{}'
      );

      // Make an API call to our FastAPI backend to analyze the schema
      const response = await backendApiInstance.post(
        '/api/data-analyst/analyze-schema',
        connectionDetails,
        {
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      const data: SchemaResponse = response.data;

      // Clear the interval
      clearInterval(progressInterval);

      if (data.success && data.tables) {
        // Add selected property to each table
        const tablesWithSelection = data.tables.map((table) => ({
          ...table,
          selected: true,
        }));

        setSchemaState({
          tables: tablesWithSelection,
          loading: false,
          error: null,
          progress: 100,
        });

        // Pre-select all tables
        setSelectedTables(data.tables.map((table) => table.name));
      } else {
        setSchemaState({
          tables: [],
          loading: false,
          error: data.error || 'Failed to analyze schema',
          progress: 100,
        });
      }
    } catch (error: any) {
      setSchemaState({
        tables: [],
        loading: false,
        error: error?.response?.data?.error || 'An unexpected error occurred',
        progress: 100,
      });
      console.error('Schema analysis error:', error);
    }
  }

  function toggleTableSelection(tableName: string) {
    setSelectedTables((prev) => {
      if (prev.includes(tableName)) {
        return prev.filter((name) => name !== tableName);
      } else {
        return [...prev, tableName];
      }
    });
  }

  function toggleAllTables(checked: boolean) {
    if (checked) {
      setSelectedTables(schemaState.tables.map((table) => table.name));
    } else {
      setSelectedTables([]);
    }
  }

  function proceedToNextStep() {
    // Save the selected tables before proceeding
    localStorage.setItem('selectedTables', JSON.stringify(selectedTables));

    // Proceed to next step
    router.push('/onboarding/customization');
  }

  return (
    <div className='container max-w-4xl py-10 mx-auto'>
      <Stepper
        activeStep={1}
        className='mb-8'
      >
        <Step title='Database Connection' />
        <Step title='Schema Analysis' />
        <Step title='Customization' />
        <Step title='Done' />
      </Stepper>

      <Card className='w-full border-border bg-card'>
        <CardHeader>
          <CardTitle>Analyzing Your Database Schema</CardTitle>
          <CardDescription>
            We&apos;re scanning your database to understand its structure. You
            can select which tables you want to include in your analysis.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {schemaState.loading && (
            <div className='space-y-4'>
              <div className='flex items-center gap-4'>
                <Loader2 className='h-5 w-5 animate-spin text-primary' />
                <span>Analyzing your database schema...</span>
              </div>
              <Progress
                value={schemaState.progress}
                className='w-full h-2 bg-muted'
              />
              <div className='text-sm text-muted-foreground'>
                This may take a few minutes depending on the size of your
                database.
              </div>
            </div>
          )}

          {!schemaState.loading && schemaState.error && (
            <Alert className='bg-destructive/10 border-destructive/30 text-destructive-foreground'>
              <AlertCircle className='h-4 w-4' />
              <AlertTitle>Analysis Failed</AlertTitle>
              <AlertDescription>{schemaState.error}</AlertDescription>
              <Button
                variant='outline'
                size='sm'
                onClick={fetchSchemaInfo}
                className='mt-4 border-destructive/30 hover:bg-destructive/20'
              >
                Try Again
              </Button>
            </Alert>
          )}

          {!schemaState.loading &&
            !schemaState.error &&
            schemaState.tables.length > 0 && (
              <div className='space-y-6'>
                <Alert className='bg-green-950 border-green-800 text-green-100'>
                  <CheckCircle className='h-4 w-4 text-green-400' />
                  <AlertTitle className='text-green-100'>
                    Schema Analysis Complete
                  </AlertTitle>
                  <AlertDescription className='text-green-200'>
                    We found {schemaState.tables.length} tables in your
                    database. Select the tables you want to include in your
                    analysis.
                  </AlertDescription>
                </Alert>

                <div className='flex items-center justify-between mb-4'>
                  <div className='flex items-center space-x-2'>
                    <Checkbox
                      id='selectAll'
                      checked={
                        selectedTables.length === schemaState.tables.length
                      }
                      onCheckedChange={(checked) => toggleAllTables(!!checked)}
                      className='border-border data-[state=checked]:bg-primary data-[state=checked]:border-primary'
                    />
                    <label
                      htmlFor='selectAll'
                      className='text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70'
                    >
                      Select All Tables
                    </label>
                  </div>

                  <div className='text-sm text-muted-foreground'>
                    {selectedTables.length} of {schemaState.tables.length}{' '}
                    tables selected
                  </div>
                </div>

                <div className='rounded-md border border-border'>
                  <Table>
                    <TableHeader>
                      <TableRow className='border-border hover:bg-muted/5'>
                        <TableHead className='w-12'></TableHead>
                        <TableHead>Table Name</TableHead>
                        <TableHead>Columns</TableHead>
                        <TableHead className='text-right'>Row Count</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {schemaState.tables.map((table) => (
                        <TableRow
                          key={table.name}
                          className='border-border hover:bg-muted/10'
                        >
                          <TableCell>
                            <Checkbox
                              checked={selectedTables.includes(table.name)}
                              onCheckedChange={() =>
                                toggleTableSelection(table.name)
                              }
                              className='border-border data-[state=checked]:bg-primary data-[state=checked]:border-primary'
                            />
                          </TableCell>
                          <TableCell className='font-medium flex items-center gap-2'>
                            <TableIcon className='h-4 w-4 text-muted-foreground' />
                            {table.name}
                          </TableCell>
                          <TableCell>
                            <Badge
                              variant='outline'
                              className='bg-muted/20 border-border text-foreground'
                            >
                              {table.columns.length}
                            </Badge>
                          </TableCell>
                          <TableCell className='text-right font-mono text-muted-foreground'>
                            {table.rowCount.toLocaleString()}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>

                <div className='mt-6'>
                  <h3 className='text-lg font-medium mb-2'>Selected Tables</h3>
                  <div className='flex flex-wrap gap-2'>
                    {selectedTables.map((tableName) => (
                      <Badge
                        key={tableName}
                        className='bg-primary/20 text-primary-foreground hover:bg-primary/30 cursor-pointer'
                        onClick={() => toggleTableSelection(tableName)}
                      >
                        {tableName} <span className='ml-1 text-xs'>×</span>
                      </Badge>
                    ))}
                    {selectedTables.length === 0 && (
                      <p className='text-sm text-muted-foreground'>
                        No tables selected. Please select at least one table to
                        continue.
                      </p>
                    )}
                  </div>
                </div>

                <div className='mt-4'>
                  <h3 className='text-lg font-medium mb-2'>Table Details</h3>
                  {selectedTables.length > 0 ? (
                    <div className='space-y-4'>
                      {schemaState.tables
                        .filter((table) => selectedTables.includes(table.name))
                        .slice(0, 1) // Just show the first selected table details for simplicity
                        .map((table) => (
                          <div
                            key={table.name}
                            className='border border-border rounded-md p-4 bg-muted/5'
                          >
                            <h4 className='text-md font-medium flex items-center gap-2 mb-3'>
                              <Database className='h-4 w-4' /> {table.name}
                            </h4>
                            <div className='overflow-x-auto'>
                              <Table>
                                <TableHeader>
                                  <TableRow className='border-border hover:bg-muted/5'>
                                    <TableHead>Column</TableHead>
                                    <TableHead>Type</TableHead>
                                    <TableHead className='text-center'>
                                      Nullable
                                    </TableHead>
                                    <TableHead className='text-center'>
                                      Key
                                    </TableHead>
                                  </TableRow>
                                </TableHeader>
                                <TableBody>
                                  {table.columns.map((column) => (
                                    <TableRow
                                      key={column.name}
                                      className='border-border hover:bg-muted/10'
                                    >
                                      <TableCell className='font-medium'>
                                        {column.name}
                                      </TableCell>
                                      <TableCell className='font-mono text-sm text-muted-foreground'>
                                        {column.type}
                                      </TableCell>
                                      <TableCell className='text-center'>
                                        {column.nullable ? (
                                          <CheckCircle className='h-4 w-4 text-muted-foreground mx-auto' />
                                        ) : (
                                          <AlertCircle className='h-4 w-4 text-muted-foreground mx-auto' />
                                        )}
                                      </TableCell>
                                      <TableCell className='text-center'>
                                        {column.isPrimaryKey && (
                                          <Badge
                                            variant='default'
                                            className='bg-amber-800 hover:bg-amber-700'
                                          >
                                            PK
                                          </Badge>
                                        )}
                                        {column.isForeignKey && (
                                          <Badge
                                            variant='outline'
                                            className='bg-blue-900 border-blue-800 hover:bg-blue-800'
                                          >
                                            FK
                                          </Badge>
                                        )}
                                      </TableCell>
                                    </TableRow>
                                  ))}
                                </TableBody>
                              </Table>
                            </div>
                          </div>
                        ))}
                      {selectedTables.length > 1 && (
                        <div className='text-center text-sm text-muted-foreground py-2'>
                          <Button
                            variant='link'
                            className='text-primary'
                          >
                            View details for other selected tables
                          </Button>
                        </div>
                      )}
                    </div>
                  ) : (
                    <p className='text-sm text-muted-foreground'>
                      Select a table to view its details.
                    </p>
                  )}
                </div>
              </div>
            )}
        </CardContent>
        <CardFooter className='flex justify-between border-t border-border pt-6'>
          <Button
            variant='outline'
            onClick={() => router.push('/onboarding')}
            className='border-border bg-transparent text-foreground hover:bg-muted/20'
          >
            Back
          </Button>

          <Button
            onClick={proceedToNextStep}
            disabled={
              schemaState.loading ||
              !!schemaState.error ||
              selectedTables.length === 0
            }
            className='bg-primary hover:bg-primary/90 text-primary-foreground'
          >
            Continue
          </Button>
        </CardFooter>
      </Card>
    </div>
  );
}
