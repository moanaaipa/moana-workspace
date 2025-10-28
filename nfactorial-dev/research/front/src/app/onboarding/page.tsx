'use client';

import { useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import * as z from 'zod';
import { useRouter } from 'next/navigation';

import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { AlertCircle, CheckCircle, Loader2 } from 'lucide-react';
import { Stepper, Step } from '@/components/ui/stepper';
import backendApiInstance from '@/services';

const databaseFormSchema = z.object({
  dbType: z.string({
    required_error: 'Please select a database type.',
  }),
  host: z.string().min(1, 'Host is required'),
  port: z.string().min(1, 'Port is required'),
  database: z.string().min(1, 'Database name is required'),
  username: z.string().min(1, 'Username is required'),
  password: z.string().min(1, 'Password is required'),
  ssl: z.boolean().optional(),
});

type DatabaseFormValues = z.infer<typeof databaseFormSchema>;

// Connection status types
type ConnectionStatus = 'idle' | 'testing' | 'success' | 'error';

export default function OnboardingPage() {
  const router = useRouter();
  const [activeStep, setActiveStep] = useState(0);
  const [connectionStatus, setConnectionStatus] =
    useState<ConnectionStatus>('idle');
  const [errorMessage, setErrorMessage] = useState('');
  const [showIPInfo, setShowIPInfo] = useState(false);

  // Default form values
  const defaultValues: Partial<DatabaseFormValues> = {
    dbType: 'postgresql',
    host: '',
    port: '',
    database: '',
    username: '',
    password: '',
    ssl: true,
  };

  const form = useForm<DatabaseFormValues>({
    resolver: zodResolver(databaseFormSchema),
    defaultValues,
    mode: 'onChange',
  });

  const [timeoutCounter, setTimeoutCounter] = useState(5);

  async function testConnection(values: DatabaseFormValues) {
    setConnectionStatus('testing');
    setErrorMessage('');
    setShowIPInfo(false);
    setTimeoutCounter(5);

    // Start countdown timer
    const timer = setInterval(() => {
      setTimeoutCounter((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    try {
      // Here you would make an API call to your backend to test the connection
      const response = await backendApiInstance.post(
        '/api/data-analyst/test-connection',
        {
          ...values,
        },
        {
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      // Clear the timer once we get a response
      clearInterval(timer);

      const data = response.data;

      if (data.success) {
        setConnectionStatus('success');
      } else {
        setConnectionStatus('error');

        // Check if it's a firewall issue
        if (
          data.error?.toLowerCase().includes('firewall') ||
          data.error?.toLowerCase().includes('timed out') ||
          data.error?.toLowerCase().includes('timeout') ||
          data.error?.toLowerCase().includes('access denied') ||
          data.error?.toLowerCase().includes('connection')
        ) {
          setShowIPInfo(true);
          setErrorMessage(data.error);
        } else {
          setErrorMessage(data.error || 'Failed to connect to database');
        }
      }
    } catch (error: any) {
      // Clear the timer if there's an error
      clearInterval(timer);

      setConnectionStatus('error');

      // Try to parse error response if available
      if (error.response && error.response.data) {
        const responseData = error.response.data;
        // If there's an error message in the response that suggests firewall issues
        if (
          responseData.error &&
          (responseData.error.toLowerCase().includes('firewall') ||
            responseData.error.toLowerCase().includes('timeout') ||
            responseData.error.toLowerCase().includes('timed out'))
        ) {
          setShowIPInfo(true);
          setErrorMessage(responseData.error);
        } else {
          setErrorMessage(
            responseData.error || 'Failed to connect to database'
          );
        }
      } else {
        // If the error message itself suggests firewall issues
        const errorMsg = error.message || 'An unexpected error occurred';
        if (
          errorMsg.toLowerCase().includes('timeout') ||
          errorMsg.toLowerCase().includes('timed out') ||
          errorMsg.toLowerCase().includes('connection refused')
        ) {
          setShowIPInfo(true);
          setErrorMessage(
            'Connection timed out. This database appears to be behind a firewall.'
          );
        } else {
          setErrorMessage(errorMsg);
        }
      }

      console.error('Connection test error:', error);
    }
  }

  function onSubmit(values: DatabaseFormValues) {
    testConnection(values);
  }

  function proceedToNextStep() {
    // Save the connection details to state/context/localStorage before proceeding
    localStorage.setItem('dbConnection', JSON.stringify(form.getValues()));

    // Proceed to next step
    setActiveStep(1);
    router.push('/onboarding/schema-analysis');
  }

  return (
    <div className='container max-w-4xl py-10 mx-auto'>
      <Stepper
        activeStep={activeStep}
        className='mb-8'
      >
        <Step title='Database Connection' />
        <Step title='Schema Analysis' />
        <Step title='Customization' />
        <Step title='Done' />
      </Stepper>

      <Card className='w-full border-border bg-card'>
        <CardHeader>
          <CardTitle>Connect Your Database</CardTitle>
          <CardDescription>
            Provide your database credentials to get started. We need this to
            analyze your schema and provide AI-powered insights.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Form {...form}>
            <form
              onSubmit={form.handleSubmit(onSubmit)}
              className='space-y-6'
            >
              <FormField
                control={form.control}
                name='dbType'
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Database Type</FormLabel>
                    <Select
                      onValueChange={field.onChange}
                      defaultValue={field.value}
                    >
                      <FormControl>
                        <SelectTrigger className='bg-muted text-foreground border-border'>
                          <SelectValue placeholder='Select database type' />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent>
                        <SelectItem value='postgresql'>PostgreSQL</SelectItem>
                        <SelectItem value='mysql'>MySQL</SelectItem>
                        <SelectItem value='mssql'>
                          Microsoft SQL Server
                        </SelectItem>
                        <SelectItem value='oracle'>Oracle</SelectItem>
                        <SelectItem value='snowflake'>Snowflake</SelectItem>
                        <SelectItem value='bigquery'>BigQuery</SelectItem>
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className='grid grid-cols-2 gap-4'>
                <FormField
                  control={form.control}
                  name='host'
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Host</FormLabel>
                      <FormControl>
                        <Input
                          placeholder='localhost or 127.0.0.1'
                          className='bg-muted text-foreground border-border'
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name='port'
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Port</FormLabel>
                      <FormControl>
                        <Input
                          placeholder='5432'
                          className='bg-muted text-foreground border-border'
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <FormField
                control={form.control}
                name='database'
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Database Name</FormLabel>
                    <FormControl>
                      <Input
                        placeholder='my_database'
                        className='bg-muted text-foreground border-border'
                        {...field}
                      />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <div className='grid grid-cols-2 gap-4'>
                <FormField
                  control={form.control}
                  name='username'
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Username</FormLabel>
                      <FormControl>
                        <Input
                          placeholder='db_user'
                          className='bg-muted text-foreground border-border'
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name='password'
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Password</FormLabel>
                      <FormControl>
                        <Input
                          type='password'
                          placeholder='••••••••'
                          className='bg-muted text-foreground border-border'
                          {...field}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              {connectionStatus === 'error' && !showIPInfo && (
                <Alert
                  variant='destructive'
                  className='bg-destructive/10 border-destructive/30 text-destructive-foreground'
                >
                  <AlertCircle className='h-4 w-4' />
                  <AlertTitle>Connection Failed</AlertTitle>
                  <AlertDescription>{errorMessage}</AlertDescription>
                </Alert>
              )}

              {connectionStatus === 'success' && (
                <Alert className='bg-green-950 border-green-800 text-green-100'>
                  <CheckCircle className='h-4 w-4 text-green-400' />
                  <AlertTitle className='text-green-100'>
                    Connection Successful
                  </AlertTitle>
                  <AlertDescription className='text-green-200'>
                    Your database connection is working correctly.
                  </AlertDescription>
                </Alert>
              )}

              {showIPInfo && (
                <Alert className='bg-blue-950 border-blue-800 text-blue-100'>
                  <AlertCircle className='h-4 w-4 text-blue-400' />
                  <AlertTitle className='text-blue-100'>
                    Firewall Configuration Required
                  </AlertTitle>
                  <AlertDescription className='text-blue-200'>
                    <p className='mb-2'>
                      {errorMessage ||
                        "Your database appears to be behind a firewall. To connect, please add our servers to your database's allowlist:"}
                    </p>
                    <div className='space-y-2 my-3'>
                      <div className='flex justify-between items-center p-2 rounded bg-blue-900'>
                        <code className='font-mono'>64.227.125.30</code>
                        <Button
                          size='sm'
                          variant='outline'
                          onClick={() =>
                            navigator.clipboard.writeText('64.227.125.30')
                          }
                          className='text-xs bg-transparent border-blue-600 text-blue-100 hover:bg-blue-800'
                        >
                          Copy
                        </Button>
                      </div>
                      <div className='flex justify-between items-center p-2 rounded bg-blue-900'>
                        <code className='font-mono'>64.227.120.79</code>
                        <Button
                          size='sm'
                          variant='outline'
                          onClick={() =>
                            navigator.clipboard.writeText('64.227.120.79')
                          }
                          className='text-xs bg-transparent border-blue-600 text-blue-100 hover:bg-blue-800'
                        >
                          Copy
                        </Button>
                      </div>
                    </div>
                    <div className='mt-3 space-y-2'>
                      <p className='font-medium'>
                        Instructions for common database providers:
                      </p>
                      <ul className='list-disc pl-5 space-y-1 text-sm'>
                        <li>
                          <span className='font-medium'>DigitalOcean:</span> Go
                          to Settings → Trusted Sources → Add New Trusted Source
                        </li>
                        <li>
                          <span className='font-medium'>AWS RDS:</span> Modify
                          Security Group → Add inbound rule → Custom TCP on your
                          database port
                        </li>
                        <li>
                          <span className='font-medium'>Azure:</span> Networking
                          → Add client IP → Enter our IPs above
                        </li>
                      </ul>
                    </div>
                    <p className='mt-3'>
                      Once you&apos;ve updated your firewall settings, try
                      connecting again.
                    </p>
                  </AlertDescription>
                </Alert>
              )}

              <div className='flex justify-between'>
                <Button
                  type='submit'
                  disabled={connectionStatus === 'testing'}
                  className='bg-primary hover:bg-primary/90 text-primary-foreground'
                >
                  {connectionStatus === 'testing' ? (
                    <>
                      <Loader2 className='mr-2 h-4 w-4 animate-spin' />
                      Testing Connection{' '}
                      {timeoutCounter > 0 && `(${timeoutCounter}s)`}
                    </>
                  ) : (
                    'Test Connection'
                  )}
                </Button>

                <Button
                  type='button'
                  onClick={proceedToNextStep}
                  disabled={connectionStatus !== 'success'}
                  className='ml-auto bg-primary hover:bg-primary/90 text-primary-foreground'
                >
                  Next Step
                </Button>
              </div>
            </form>
          </Form>
        </CardContent>
      </Card>
    </div>
  );
}
