'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import * as z from 'zod';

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
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import {
  AlertCircle,
  CheckCircle,
  MessageSquare,
  Code,
  Play,
  Download,
  LineChart,
  Database,
  Search,
  Sparkles,
  BarChart,
  PieChart,
  Loader2,
  Settings,
  History,
  Bookmark,
  HelpCircle,
  TableIcon,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import backendApiInstance from '@/services';

// Define the form schema
const queryFormSchema = z.object({
  prompt: z.string().min(1, 'Please enter a query prompt'),
});

type QueryFormValues = z.infer<typeof queryFormSchema>;

// Types for query data
interface QueryResult {
  success: boolean;
  data?: any[];
  columns?: string[];
  error?: string;
  message?: string;
}

interface TextToSQLResponse {
  success: boolean;
  sql?: string;
  explanation?: string;
  error?: string;
}

interface AnalyzerSettings {
  projectName: string;
  description?: string;
  colorTheme: string;
  featuresEnabled: {
    textToSql: boolean;
    visualizations: boolean;
    insights: boolean;
    dataAlerts: boolean;
    sharing: boolean;
    scheduling: boolean;
  };
  visualizationTypes: {
    barChart: boolean;
    lineChart: boolean;
    pieChart: boolean;
    scatterPlot: boolean;
    table: boolean;
    heatmap: boolean;
  };
  defaultResults: number;
}

// Example query suggestions
const querySuggestions = [
  'Show me all customers who made purchases last month',
  'What are the top 10 products by revenue?',
  'Calculate the monthly growth rate of new users',
  'Find orders with unusual payment patterns',
  'Which products have the highest profit margin?',
  'Show me sales trends over the past year',
];

// Recent queries (would typically come from backend)
const recentQueries = [
  {
    id: 1,
    text: "SELECT * FROM orders WHERE created_at > '2023-01-01'",
    prompt: 'Show me orders from this year',
  },
  {
    id: 2,
    text: 'SELECT customer_id, COUNT(*) as order_count FROM orders GROUP BY customer_id ORDER BY order_count DESC LIMIT 10',
    prompt: 'Who are our top 10 customers by number of orders?',
  },
  {
    id: 3,
    text: 'SELECT category, SUM(revenue) as total_revenue FROM products GROUP BY category ORDER BY total_revenue DESC',
    prompt: 'Show revenue by product category',
  },
];

export default function AnalyticsPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState('query');
  const [isLoading, setIsLoading] = useState(false);
  const [sqlQuery, setSqlQuery] = useState('');
  const [queryExplanation, setQueryExplanation] = useState('');
  const [queryResult, setQueryResult] = useState<QueryResult | null>(null);
  const [connectionId, setConnectionId] = useState<string | null>(null);
  const [settings, setSettings] = useState<AnalyzerSettings | null>(null);
  const [selectedTables, setSelectedTables] = useState<string[]>([]);
  const [selectedVisualization, setSelectedVisualization] =
    useState<string>('table');

  const form = useForm<QueryFormValues>({
    resolver: zodResolver(queryFormSchema),
    defaultValues: {
      prompt: '',
    },
  });

  // Sample data for visualizations
  const sampleData = [
    { month: 'Jan', revenue: 4000, profit: 2400, units: 240 },
    { month: 'Feb', revenue: 3000, profit: 1398, units: 210 },
    { month: 'Mar', revenue: 2000, profit: 9800, units: 290 },
    { month: 'Apr', revenue: 2780, profit: 3908, units: 200 },
    { month: 'May', revenue: 1890, profit: 4800, units: 218 },
    { month: 'Jun', revenue: 2390, profit: 3800, units: 250 },
    { month: 'Jul', revenue: 3490, profit: 4300, units: 210 },
  ];

  useEffect(() => {
    // Load settings and configuration
    const loadSettings = () => {
      try {
        // Get connection details
        const connectionDetails = localStorage.getItem('dbConnection');
        if (!connectionDetails) {
          router.push('/onboarding');
          return;
        }

        // Get selected tables
        const tableSelections = localStorage.getItem('selectedTables');
        if (tableSelections) {
          setSelectedTables(JSON.parse(tableSelections));
        }

        // Get analyzer settings
        const analyzerSettings = localStorage.getItem('analyzerSettings');
        if (analyzerSettings) {
          setSettings(JSON.parse(analyzerSettings));
        } else {
          // Default settings if none saved
          setSettings({
            projectName: 'My Data Analyst',
            description: 'AI-powered analysis of my database',
            colorTheme: 'dark',
            featuresEnabled: {
              textToSql: true,
              visualizations: true,
              insights: true,
              dataAlerts: false,
              sharing: false,
              scheduling: false,
            },
            visualizationTypes: {
              barChart: true,
              lineChart: true,
              pieChart: true,
              scatterPlot: false,
              table: true,
              heatmap: false,
            },
            defaultResults: 100,
          });
        }

        // Set connection ID for API calls
        setConnectionId('current-connection');
      } catch (error) {
        console.error('Error loading settings:', error);
      }
    };

    loadSettings();
  }, [router]);

  async function generateSQLQuery(values: QueryFormValues) {
    setIsLoading(true);
    setSqlQuery('');
    setQueryExplanation('');
    setQueryResult(null);

    try {
      // In a real app, call your text-to-SQL API
      // For demo purposes, we'll simulate a response
      await new Promise((resolve) => setTimeout(resolve, 1500));

      // Create a sample SQL query based on the prompt
      let generatedSQL = '';
      let explanation = '';

      if (
        values.prompt.toLowerCase().includes('top 10') ||
        values.prompt.toLowerCase().includes('top ten')
      ) {
        generatedSQL = `SELECT product_name, SUM(order_items.quantity * products.price) as revenue
FROM order_items
JOIN products ON order_items.product_id = products.id
GROUP BY products.id, product_name
ORDER BY revenue DESC
LIMIT 10`;
        explanation =
          'This query identifies the top 10 products by revenue. It joins the order_items table with products, calculates the total revenue for each product, and returns the top 10 results.';
      } else if (
        values.prompt.toLowerCase().includes('month') ||
        values.prompt.toLowerCase().includes('trend')
      ) {
        generatedSQL = `SELECT 
  DATE_TRUNC('month', orders.created_at) as month,
  SUM(order_items.quantity * products.price) as revenue
FROM orders
JOIN order_items ON orders.id = order_items.order_id
JOIN products ON order_items.product_id = products.id
GROUP BY month
ORDER BY month`;
        explanation =
          'This query shows monthly revenue trends. It groups order data by month and calculates the total revenue for each month.';
      } else {
        generatedSQL = `SELECT * FROM orders LIMIT 10`;
        explanation =
          'This query returns the first 10 rows from the orders table to give you a sample of the data.';
      }

      setSqlQuery(generatedSQL);
      setQueryExplanation(explanation);
      setActiveTab('sql');
    } catch (error) {
      console.error('Error generating SQL:', error);
      setQueryResult({
        success: false,
        error: 'An error occurred while generating the SQL query',
      });
    } finally {
      setIsLoading(false);
    }
  }

  async function executeQuery() {
    if (!sqlQuery) return;

    setIsLoading(true);
    setQueryResult(null);

    try {
      // In a real app, call your SQL execution API
      // For demo purposes, we'll simulate a response
      await new Promise((resolve) => setTimeout(resolve, 2000));

      // Sample data based on the type of query
      let sampleColumns: string[] = [];
      let sampleData: any[] = [];

      if (
        sqlQuery.toLowerCase().includes('group by') &&
        sqlQuery.toLowerCase().includes('revenue')
      ) {
        if (sqlQuery.toLowerCase().includes('month')) {
          // Monthly trend data
          sampleColumns = ['month', 'revenue'];
          sampleData = [
            { month: '2023-01-01', revenue: 125000 },
            { month: '2023-02-01', revenue: 136000 },
            { month: '2023-03-01', revenue: 147000 },
            { month: '2023-04-01', revenue: 152000 },
            { month: '2023-05-01', revenue: 165000 },
            { month: '2023-06-01', revenue: 173000 },
            { month: '2023-07-01', revenue: 180000 },
          ];
        } else {
          // Product revenue data
          sampleColumns = ['product_name', 'revenue'];
          sampleData = [
            { product_name: 'Premium Headphones', revenue: 254300 },
            { product_name: 'Ultra HD Monitor', revenue: 198700 },
            { product_name: 'Wireless Keyboard', revenue: 156200 },
            { product_name: 'Ergonomic Mouse', revenue: 142500 },
            { product_name: 'External SSD Drive', revenue: 137800 },
            { product_name: 'Bluetooth Speaker', revenue: 115600 },
            { product_name: 'Laptop Stand', revenue: 98400 },
            { product_name: 'USB-C Hub', revenue: 87600 },
            { product_name: 'Webcam HD', revenue: 76500 },
            { product_name: 'Noise-Canceling Microphone', revenue: 68900 },
          ];
        }
      } else {
        // Orders data
        sampleColumns = [
          'id',
          'customer_id',
          'status',
          'created_at',
          'total_amount',
        ];
        sampleData = [
          {
            id: 10001,
            customer_id: 5432,
            status: 'completed',
            created_at: '2023-07-15 14:32:10',
            total_amount: 234.5,
          },
          {
            id: 10002,
            customer_id: 1876,
            status: 'completed',
            created_at: '2023-07-15 15:47:22',
            total_amount: 119.99,
          },
          {
            id: 10003,
            customer_id: 3254,
            status: 'processing',
            created_at: '2023-07-16 09:15:43',
            total_amount: 543.21,
          },
          {
            id: 10004,
            customer_id: 9087,
            status: 'completed',
            created_at: '2023-07-16 11:22:09',
            total_amount: 76.5,
          },
          {
            id: 10005,
            customer_id: 6543,
            status: 'shipped',
            created_at: '2023-07-17 08:10:14',
            total_amount: 298.75,
          },
          {
            id: 10006,
            customer_id: 2109,
            status: 'completed',
            created_at: '2023-07-17 16:33:55',
            total_amount: 149.99,
          },
          {
            id: 10007,
            customer_id: 8765,
            status: 'processing',
            created_at: '2023-07-18 10:05:38',
            total_amount: 87.25,
          },
          {
            id: 10008,
            customer_id: 5432,
            status: 'completed',
            created_at: '2023-07-18 14:48:27',
            total_amount: 324.75,
          },
          {
            id: 10009,
            customer_id: 3099,
            status: 'shipped',
            created_at: '2023-07-19 09:30:11',
            total_amount: 159.99,
          },
          {
            id: 10010,
            customer_id: 7654,
            status: 'completed',
            created_at: '2023-07-19 17:22:49',
            total_amount: 432.1,
          },
        ];
      }

      setQueryResult({
        success: true,
        data: sampleData,
        columns: sampleColumns,
      });

      setActiveTab('results');
    } catch (error) {
      console.error('Error executing query:', error);
      setQueryResult({
        success: false,
        error: 'An error occurred while executing the query',
      });
    } finally {
      setIsLoading(false);
    }
  }

  function downloadResults() {
    if (!queryResult?.data) return;

    // Convert data to CSV
    const headers = queryResult.columns || Object.keys(queryResult.data[0]);
    const csvRows = [headers.join(',')];

    queryResult.data.forEach((row) => {
      const values = headers.map((header) => {
        const value = row[header];
        return `"${value}"`;
      });
      csvRows.push(values.join(','));
    });

    const csvContent = csvRows.join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);

    const a = document.createElement('a');
    a.setAttribute('href', url);
    a.setAttribute('download', 'query_results.csv');
    a.click();
  }

  function setQuerySuggestion(suggestion: string) {
    form.setValue('prompt', suggestion);
    form.trigger('prompt');
  }

  function setRecentQuery(query: { text: string; prompt: string }) {
    setSqlQuery(query.text);
    setQueryExplanation('This is a previously executed query.');
    form.setValue('prompt', query.prompt);
    setActiveTab('sql');
  }

  return (
    <>
      {/* Main content */}
      <main className='flex-1 container py-6 flex-grow max-w-full p-4'>
        <div className='grid grid-cols-1 md:grid-cols-4 gap-6'>
          {/* Sidebar */}
          <div className='md:col-span-1 space-y-6'>
            <Card className='border-border bg-card/50'>
              <CardHeader className='pb-3'>
                <CardTitle>Database</CardTitle>
              </CardHeader>
              <CardContent className='space-y-4'>
                <h3 className='text-sm font-medium'>Available Tables</h3>
                <div className='space-y-2'>
                  {selectedTables.map((table) => (
                    <div
                      key={table}
                      className='flex items-center justify-between py-1 px-2 rounded hover:bg-muted/20 cursor-pointer'
                    >
                      <span className='text-sm'>{table}</span>
                      <Badge
                        variant='outline'
                        className='text-xs bg-muted/20'
                      >
                        table
                      </Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card className='border-border bg-card/50'>
              <CardHeader className='pb-3'>
                <CardTitle>History</CardTitle>
              </CardHeader>
              <CardContent className='space-y-3'>
                <h3 className='text-sm font-medium'>Recent Queries</h3>
                <div className='space-y-2'>
                  {recentQueries.map((query) => (
                    <div
                      key={query.id}
                      className='text-sm py-2 px-3 rounded hover:bg-muted/20 cursor-pointer'
                      onClick={() => setRecentQuery(query)}
                    >
                      <p className='text-muted-foreground truncate'>
                        {query.prompt}
                      </p>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card className='border-border bg-card/50'>
              <CardHeader className='pb-3'>
                <CardTitle>Suggestions</CardTitle>
              </CardHeader>
              <CardContent>
                <div className='space-y-2'>
                  {querySuggestions.map((suggestion, index) => (
                    <div
                      key={index}
                      className='text-sm py-2 px-3 rounded hover:bg-primary/20 hover:text-primary-foreground cursor-pointer flex items-center'
                      onClick={() => setQuerySuggestion(suggestion)}
                    >
                      <Search className='h-3 w-3 mr-2 flex-shrink-0' />
                      <span className='truncate'>{suggestion}</span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Main content area */}
          <div className='md:col-span-3 space-y-6'>
            <Card className='border-border bg-card'>
              <CardHeader>
                <CardTitle>Ask a Question</CardTitle>
                <CardDescription>
                  Ask questions about your data in plain English, get SQL
                  queries and visualizations.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Form {...form}>
                  <form
                    onSubmit={form.handleSubmit(generateSQLQuery)}
                    className='space-y-4'
                  >
                    <FormField
                      control={form.control}
                      name='prompt'
                      render={({ field }) => (
                        <FormItem>
                          <FormControl>
                            <div className='relative'>
                              <Textarea
                                placeholder='e.g., Show me the top 10 customers by order amount for the last month'
                                className='min-h-24 pr-10 bg-muted text-foreground border-border'
                                {...field}
                              />
                              <MessageSquare className='absolute right-3 top-3 h-5 w-5 text-muted-foreground' />
                            </div>
                          </FormControl>
                          <FormDescription>
                            Be as specific as possible for better results.
                          </FormDescription>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <Button
                      type='submit'
                      disabled={isLoading}
                      className='w-full bg-primary hover:bg-primary/90 text-primary-foreground'
                    >
                      {isLoading ? (
                        <>
                          <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                          Generating...
                        </>
                      ) : (
                        <>
                          <Sparkles className='mr-2 h-4 w-4' />
                          Generate SQL Query
                        </>
                      )}
                    </Button>
                  </form>
                </Form>
              </CardContent>
            </Card>

            {(sqlQuery || queryResult) && (
              <Card className='border-border bg-card'>
                <CardHeader className='pb-0'>
                  <Tabs
                    value={activeTab}
                    onValueChange={setActiveTab}
                  >
                    <TabsList>
                      <TabsTrigger
                        value='query'
                        className='data-[state=active]:bg-muted'
                      >
                        <MessageSquare className='h-4 w-4 mr-2' />
                        Question
                      </TabsTrigger>
                      <TabsTrigger
                        value='sql'
                        className='data-[state=active]:bg-muted'
                      >
                        <Code className='h-4 w-4 mr-2' />
                        SQL
                      </TabsTrigger>
                      <TabsTrigger
                        value='results'
                        disabled={!queryResult?.success}
                        className='data-[state=active]:bg-muted'
                      >
                        <TableIcon className='h-4 w-4 mr-2' />
                        Results
                      </TabsTrigger>
                      <TabsTrigger
                        value='visualization'
                        disabled={!queryResult?.success}
                        className='data-[state=active]:bg-muted'
                      >
                        <LineChart className='h-4 w-4 mr-2' />
                        Visualization
                      </TabsTrigger>
                    </TabsList>
                  </Tabs>
                </CardHeader>
                <CardContent className='pt-6'>
                  <Tabs>
                    <TabsContent
                      value='query'
                      className='mt-0'
                    >
                      {form.getValues().prompt && (
                        <div className='p-4 rounded-md bg-muted/10 border border-border'>
                          <p className='font-medium mb-2'>Your Question:</p>
                          <p>{form.getValues().prompt}</p>
                        </div>
                      )}
                    </TabsContent>

                    <TabsContent
                      value='sql'
                      className='mt-0'
                    >
                      {sqlQuery && (
                        <div className='space-y-4'>
                          <div className='rounded-md overflow-hidden border border-border'>
                            <pre className='p-4 bg-muted/10 overflow-x-auto'>
                              <code className='text-sm text-foreground'>
                                {sqlQuery}
                              </code>
                            </pre>
                          </div>

                          {queryExplanation && (
                            <div className='p-4 rounded-md bg-muted/10 border border-border'>
                              <p className='font-medium mb-2'>Explanation:</p>
                              <p className='text-muted-foreground'>
                                {queryExplanation}
                              </p>
                            </div>
                          )}

                          <div className='flex justify-between'>
                            <Button
                              variant='outline'
                              size='sm'
                              className='border-border bg-transparent text-foreground hover:bg-muted/20'
                              onClick={() => {
                                navigator.clipboard.writeText(sqlQuery);
                              }}
                            >
                              Copy SQL
                            </Button>

                            <Button
                              onClick={executeQuery}
                              disabled={isLoading}
                              className='bg-primary hover:bg-primary/90 text-primary-foreground'
                            >
                              {isLoading ? (
                                <>
                                  <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                                  Running...
                                </>
                              ) : (
                                <>
                                  <Play className='mr-2 h-4 w-4' />
                                  Run Query
                                </>
                              )}
                            </Button>
                          </div>
                        </div>
                      )}
                    </TabsContent>

                    <TabsContent
                      value='results'
                      className='mt-0'
                    >
                      {queryResult?.success &&
                        queryResult.data &&
                        queryResult.data.length > 0 && (
                          <div className='space-y-4'>
                            <div className='rounded-md border border-border overflow-auto max-h-96'>
                              <Table>
                                <TableHeader>
                                  <TableRow className='border-border hover:bg-muted/5'>
                                    {queryResult.columns?.map((column, i) => (
                                      <TableHead key={i}>{column}</TableHead>
                                    ))}
                                  </TableRow>
                                </TableHeader>
                                <TableBody>
                                  {queryResult.data.map((row, rowIndex) => (
                                    <TableRow
                                      key={rowIndex}
                                      className='border-border hover:bg-muted/10'
                                    >
                                      {queryResult.columns?.map(
                                        (column, colIndex) => (
                                          <TableCell key={colIndex}>
                                            {row[column]?.toString() || ''}
                                          </TableCell>
                                        )
                                      )}
                                    </TableRow>
                                  ))}
                                </TableBody>
                              </Table>
                            </div>

                            <div className='flex justify-between items-center'>
                              <div className='text-sm text-muted-foreground'>
                                {queryResult.data.length} results
                              </div>
                              <Button
                                variant='outline'
                                onClick={downloadResults}
                                className='border-border bg-transparent text-foreground hover:bg-muted/20'
                              >
                                <Download className='h-4 w-4 mr-2' />
                                Download CSV
                              </Button>
                            </div>
                          </div>
                        )}

                      {queryResult?.success &&
                        (!queryResult.data ||
                          queryResult.data.length === 0) && (
                          <Alert className='bg-muted/10 border-border text-foreground'>
                            <CheckCircle className='h-4 w-4 text-primary' />
                            <AlertTitle>Query executed successfully</AlertTitle>
                            <AlertDescription>
                              No results were returned. This might be a write
                              operation or a query that matches no data.
                            </AlertDescription>
                          </Alert>
                        )}
                    </TabsContent>

                    <TabsContent
                      value='visualization'
                      className='mt-0'
                    >
                      {queryResult?.success &&
                        queryResult.data &&
                        queryResult.data.length > 0 && (
                          <div className='space-y-4'>
                            <div className='p-4 rounded-md bg-muted/10 border border-border'>
                              <p className='font-medium mb-2'>
                                Select a visualization type:
                              </p>
                              <div className='flex flex-wrap gap-2 mt-2'>
                                <Badge
                                  variant={
                                    selectedVisualization === 'table'
                                      ? 'default'
                                      : 'outline'
                                  }
                                  className={`cursor-pointer ${selectedVisualization === 'table' ? 'bg-primary' : 'bg-muted/20 border-border'}`}
                                  onClick={() =>
                                    setSelectedVisualization('table')
                                  }
                                >
                                  <TableIcon className='h-3 w-3 mr-1' />
                                  Table
                                </Badge>
                                <Badge
                                  variant={
                                    selectedVisualization === 'bar'
                                      ? 'default'
                                      : 'outline'
                                  }
                                  className={`cursor-pointer ${selectedVisualization === 'bar' ? 'bg-primary' : 'bg-muted/20 border-border'}`}
                                  onClick={() =>
                                    setSelectedVisualization('bar')
                                  }
                                >
                                  <BarChart className='h-3 w-3 mr-1' />
                                  Bar Chart
                                </Badge>
                                <Badge
                                  variant={
                                    selectedVisualization === 'line'
                                      ? 'default'
                                      : 'outline'
                                  }
                                  className={`cursor-pointer ${selectedVisualization === 'line' ? 'bg-primary' : 'bg-muted/20 border-border'}`}
                                  onClick={() =>
                                    setSelectedVisualization('line')
                                  }
                                >
                                  <LineChart className='h-3 w-3 mr-1' />
                                  Line Chart
                                </Badge>
                                <Badge
                                  variant={
                                    selectedVisualization === 'pie'
                                      ? 'default'
                                      : 'outline'
                                  }
                                  className={`cursor-pointer ${selectedVisualization === 'pie' ? 'bg-primary' : 'bg-muted/20 border-border'}`}
                                  onClick={() =>
                                    setSelectedVisualization('pie')
                                  }
                                >
                                  <PieChart className='h-3 w-3 mr-1' />
                                  Pie Chart
                                </Badge>
                              </div>
                            </div>

                            <div className='h-80 bg-muted/10 rounded-md border border-border flex items-center justify-center'>
                              {selectedVisualization === 'table' ? (
                                <div className='w-full p-4 overflow-auto'>
                                  <Table>
                                    <TableHeader>
                                      <TableRow className='border-border hover:bg-muted/5'>
                                        {queryResult.columns?.map(
                                          (column, i) => (
                                            <TableHead key={i}>
                                              {column}
                                            </TableHead>
                                          )
                                        )}
                                      </TableRow>
                                    </TableHeader>
                                    <TableBody>
                                      {queryResult.data
                                        .slice(0, 5)
                                        .map((row, rowIndex) => (
                                          <TableRow
                                            key={rowIndex}
                                            className='border-border hover:bg-muted/10'
                                          >
                                            {queryResult.columns?.map(
                                              (column, colIndex) => (
                                                <TableCell key={colIndex}>
                                                  {row[column]?.toString() ||
                                                    ''}
                                                </TableCell>
                                              )
                                            )}
                                          </TableRow>
                                        ))}
                                    </TableBody>
                                  </Table>
                                </div>
                              ) : selectedVisualization === 'bar' ? (
                                <div className='w-full h-full flex items-center justify-center'>
                                  <div className='text-center'>
                                    <BarChart className='h-10 w-10 mx-auto mb-2 text-primary' />
                                    <p className='text-muted-foreground'>
                                      Bar Chart Visualization
                                    </p>
                                    <p className='text-xs text-muted-foreground mt-2'>
                                      (In a production app, this would display
                                      an actual Bar Chart visualization)
                                    </p>
                                  </div>
                                </div>
                              ) : selectedVisualization === 'line' ? (
                                <div className='w-full h-full flex items-center justify-center'>
                                  <div className='text-center'>
                                    <LineChart className='h-10 w-10 mx-auto mb-2 text-primary' />
                                    <p className='text-muted-foreground'>
                                      Line Chart Visualization
                                    </p>
                                    <p className='text-xs text-muted-foreground mt-2'>
                                      (In a production app, this would display
                                      an actual Line Chart visualization)
                                    </p>
                                  </div>
                                </div>
                              ) : (
                                <div className='w-full h-full flex items-center justify-center'>
                                  <div className='text-center'>
                                    <PieChart className='h-10 w-10 mx-auto mb-2 text-primary' />
                                    <p className='text-muted-foreground'>
                                      Pie Chart Visualization
                                    </p>
                                    <p className='text-xs text-muted-foreground mt-2'>
                                      (In a production app, this would display
                                      an actual Pie Chart visualization)
                                    </p>
                                  </div>
                                </div>
                              )}
                            </div>

                            <div className='flex flex-col gap-2 p-4 rounded-md bg-muted/10 border border-border'>
                              <h3 className='text-sm font-medium'>
                                AI-Generated Insights
                              </h3>
                              <p className='text-sm text-muted-foreground'>
                                {sqlQuery.toLowerCase().includes('month')
                                  ? 'Monthly revenue shows a consistent growth trend with an average increase of 7.3% month-over-month. The strongest growth was between May and June 2023 (4.8%).'
                                  : sqlQuery.toLowerCase().includes('product')
                                    ? 'Premium Headphones is your top-performing product, generating 254,300 in revenue. The top 3 products account for 46% of your total revenue.'
                                    : 'Orders show a consistent pattern with an average order value of $242.70. Most orders are completed within 2 days of being placed.'}
                              </p>
                            </div>

                            <div className='flex justify-end'>
                              <Button
                                variant='outline'
                                className='border-border bg-transparent text-foreground hover:bg-muted/20'
                              >
                                <Bookmark className='h-4 w-4 mr-2' />
                                Save Visualization
                              </Button>
                            </div>
                          </div>
                        )}
                    </TabsContent>
                  </Tabs>
                </CardContent>
              </Card>
            )}

            {/* AI Insights Card - only shown when there are query results */}
            {queryResult?.success &&
              queryResult.data &&
              queryResult.data.length > 0 && (
                <Card className='border-border bg-card'>
                  <CardHeader>
                    <CardTitle className='flex items-center gap-2'>
                      <Sparkles className='h-5 w-5 text-primary' />
                      AI Insights
                    </CardTitle>
                    <CardDescription>
                      Automated analysis of your query results
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className='space-y-4'>
                      {/* General Stats */}
                      <div className='p-4 rounded-md bg-muted/10 border border-border'>
                        <h3 className='text-sm font-medium mb-2'>
                          Key Statistics
                        </h3>
                        <div className='grid grid-cols-2 gap-4'>
                          {queryResult.columns?.includes('revenue') && (
                            <>
                              <div>
                                <p className='text-xs text-muted-foreground'>
                                  Total Revenue
                                </p>
                                <p className='text-lg font-medium'>
                                  {queryResult.data
                                    .reduce(
                                      (acc, row) => acc + Number(row.revenue),
                                      0
                                    )
                                    .toLocaleString('en-US', {
                                      style: 'currency',
                                      currency: 'USD',
                                      minimumFractionDigits: 0,
                                      maximumFractionDigits: 0,
                                    })}
                                </p>
                              </div>
                              <div>
                                <p className='text-xs text-muted-foreground'>
                                  Average
                                </p>
                                <p className='text-lg font-medium'>
                                  {(
                                    queryResult.data.reduce(
                                      (acc, row) => acc + Number(row.revenue),
                                      0
                                    ) / queryResult.data.length
                                  ).toLocaleString('en-US', {
                                    style: 'currency',
                                    currency: 'USD',
                                    minimumFractionDigits: 0,
                                    maximumFractionDigits: 0,
                                  })}
                                </p>
                              </div>
                            </>
                          )}

                          {queryResult.columns?.includes('total_amount') && (
                            <>
                              <div>
                                <p className='text-xs text-muted-foreground'>
                                  Total Order Value
                                </p>
                                <p className='text-lg font-medium'>
                                  {queryResult.data
                                    .reduce(
                                      (acc, row) =>
                                        acc + Number(row.total_amount),
                                      0
                                    )
                                    .toLocaleString('en-US', {
                                      style: 'currency',
                                      currency: 'USD',
                                      minimumFractionDigits: 2,
                                      maximumFractionDigits: 2,
                                    })}
                                </p>
                              </div>
                              <div>
                                <p className='text-xs text-muted-foreground'>
                                  Average Order
                                </p>
                                <p className='text-lg font-medium'>
                                  {(
                                    queryResult.data.reduce(
                                      (acc, row) =>
                                        acc + Number(row.total_amount),
                                      0
                                    ) / queryResult.data.length
                                  ).toLocaleString('en-US', {
                                    style: 'currency',
                                    currency: 'USD',
                                    minimumFractionDigits: 2,
                                    maximumFractionDigits: 2,
                                  })}
                                </p>
                              </div>
                            </>
                          )}

                          <div>
                            <p className='text-xs text-muted-foreground'>
                              Data Points
                            </p>
                            <p className='text-lg font-medium'>
                              {queryResult.data.length.toLocaleString()}
                            </p>
                          </div>
                        </div>
                      </div>

                      {/* AI Analysis */}
                      <div className='p-4 rounded-md bg-muted/10 border border-border'>
                        <h3 className='text-sm font-medium mb-2'>
                          AI Analysis
                        </h3>
                        <div className='space-y-2 text-sm text-muted-foreground'>
                          {sqlQuery.toLowerCase().includes('month') ? (
                            <>
                              <p>
                                The data reveals a consistent upward trend in
                                monthly revenue, with a total growth of 44% from
                                January to July.
                              </p>
                              <p>
                                The most significant month-over-month increase
                                was between April and May (8.6%), suggesting
                                effective business initiatives during this
                                period.
                              </p>
                              <p>
                                If this growth trend continues, you can expect
                                to reach 200,000 in monthly revenue by
                                September.
                              </p>
                            </>
                          ) : sqlQuery.toLowerCase().includes('product') ? (
                            <>
                              <p>
                                Your product catalog shows significant revenue
                                concentration, with the top 3 products
                                accounting for 46% of total revenue.
                              </p>
                              <p>
                                Consider promoting mid-tier products to reduce
                                dependence on top performers and diversify
                                revenue streams.
                              </p>
                              <p>
                                Products like &quot;USB-C Hub&quot; and "Webcam
                                HD" may benefit from bundling strategies as
                                they're typical accessories for your higher-end
                                items.
                              </p>
                            </>
                          ) : (
                            <>
                              <p>
                                Order processing efficiency is strong, with 60%
                                of orders moving to "completed" status within 48
                                hours.
                              </p>
                              <p>
                                Customer ID 5432 appears twice in this dataset,
                                suggesting a repeat customer worth investigating
                                for loyalty patterns.
                              </p>
                              <p>
                                The average order value of $242.70 is 15% higher
                                than your industry benchmark of $210.50 based on
                                available market data.
                              </p>
                            </>
                          )}
                        </div>
                      </div>

                      {/* Recommendations */}
                      <div className='p-4 rounded-md bg-primary/10 border border-primary/20'>
                        <h3 className='text-sm font-medium mb-2 text-primary'>
                          Recommendations
                        </h3>
                        <ul className='space-y-2 text-sm'>
                          {sqlQuery.toLowerCase().includes('month') ? (
                            <>
                              <li className='flex items-start gap-2'>
                                <CheckCircle className='h-4 w-4 text-primary mt-0.5 flex-shrink-0' />
                                <span>
                                  Set up alerts for any monthly revenue drops
                                  below 5% growth to catch potential issues
                                  early
                                </span>
                              </li>
                              <li className='flex items-start gap-2'>
                                <CheckCircle className='h-4 w-4 text-primary mt-0.5 flex-shrink-0' />
                                <span>
                                  Analyze April-May campaigns to identify
                                  successful strategies for future
                                  implementation
                                </span>
                              </li>
                            </>
                          ) : sqlQuery.toLowerCase().includes('product') ? (
                            <>
                              <li className='flex items-start gap-2'>
                                <CheckCircle className='h-4 w-4 text-primary mt-0.5 flex-shrink-0' />
                                <span>
                                  Create product bundles that pair top-selling
                                  items with mid-tier products
                                </span>
                              </li>
                              <li className='flex items-start gap-2'>
                                <CheckCircle className='h-4 w-4 text-primary mt-0.5 flex-shrink-0' />
                                <span>
                                  Evaluate inventory levels for top products to
                                  ensure consistent availability
                                </span>
                              </li>
                            </>
                          ) : (
                            <>
                              <li className='flex items-start gap-2'>
                                <CheckCircle className='h-4 w-4 text-primary mt-0.5 flex-shrink-0' />
                                <span>
                                  Create a targeted promotion for customer ID
                                  5432 based on their purchase history
                                </span>
                              </li>
                              <li className='flex items-start gap-2'>
                                <CheckCircle className='h-4 w-4 text-primary mt-0.5 flex-shrink-0' />
                                <span>
                                  Investigate the processing time for orders
                                  with "shipping" status to optimize fulfillment
                                </span>
                              </li>
                            </>
                          )}
                          <li className='flex items-start gap-2'>
                            <CheckCircle className='h-4 w-4 text-primary mt-0.5 flex-shrink-0' />
                            <span>
                              Run a deeper analysis with the suggested follow-up
                              query below
                            </span>
                          </li>
                        </ul>
                      </div>

                      {/* Suggested follow-up queries */}
                      <div>
                        <h3 className='text-sm font-medium mb-2'>
                          Suggested Follow-up Queries
                        </h3>
                        <div className='space-y-2'>
                          {sqlQuery.toLowerCase().includes('month') ? (
                            <>
                              <div
                                className='text-sm py-2 px-3 rounded bg-muted/10 hover:bg-primary/10 cursor-pointer'
                                onClick={() =>
                                  setQuerySuggestion(
                                    'Break down revenue by product category for each month to identify growth drivers'
                                  )
                                }
                              >
                                <p>
                                  Break down revenue by product category for
                                  each month to identify growth drivers
                                </p>
                              </div>
                              <div
                                className='text-sm py-2 px-3 rounded bg-muted/10 hover:bg-primary/10 cursor-pointer'
                                onClick={() =>
                                  setQuerySuggestion(
                                    "Compare this year's monthly revenue with the same months last year"
                                  )
                                }
                              >
                                <p>
                                  Compare this year's monthly revenue with the
                                  same months last year
                                </p>
                              </div>
                            </>
                          ) : sqlQuery.toLowerCase().includes('product') ? (
                            <>
                              <div
                                className='text-sm py-2 px-3 rounded bg-muted/10 hover:bg-primary/10 cursor-pointer'
                                onClick={() =>
                                  setQuerySuggestion(
                                    'Show me the profit margin for each of these top products'
                                  )
                                }
                              >
                                <p>
                                  Show me the profit margin for each of these
                                  top products
                                </p>
                              </div>
                              <div
                                className='text-sm py-2 px-3 rounded bg-muted/10 hover:bg-primary/10 cursor-pointer'
                                onClick={() =>
                                  setQuerySuggestion(
                                    'What products are frequently purchased together with Premium Headphones?'
                                  )
                                }
                              >
                                <p>
                                  What products are frequently purchased
                                  together with Premium Headphones?
                                </p>
                              </div>
                            </>
                          ) : (
                            <>
                              <div
                                className='text-sm py-2 px-3 rounded bg-muted/10 hover:bg-primary/10 cursor-pointer'
                                onClick={() =>
                                  setQuerySuggestion(
                                    'Show me the average time between order creation and completion'
                                  )
                                }
                              >
                                <p>
                                  Show me the average time between order
                                  creation and completion
                                </p>
                              </div>
                              <div
                                className='text-sm py-2 px-3 rounded bg-muted/10 hover:bg-primary/10 cursor-pointer'
                                onClick={() =>
                                  setQuerySuggestion(
                                    'Show all orders from customer ID 5432 with product details'
                                  )
                                }
                              >
                                <p>
                                  Show all orders from customer ID 5432 with
                                  product details
                                </p>
                              </div>
                            </>
                          )}
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}
          </div>
        </div>
      </main>
    </>
  );
}
