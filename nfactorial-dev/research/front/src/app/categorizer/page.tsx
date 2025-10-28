'use client';

import React, { useState, useEffect } from 'react';
import { toast } from '@/hooks/use-toast';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card } from '@/components/ui/card';
import { Textarea } from '@/components/ui/textarea';
import backendApiInstance from '@/services';
import { useAuth } from '@clerk/nextjs';

const CategorizerPage = () => {
  const [files, setFiles] = useState<File[]>([]);
  const [schema, setSchema] = useState<string>(
    JSON.stringify(
      [
        {
          name: 'name',
          description: "Candidate's full name. All fields can be null.",
        },
        {
          name: 'skills',
          description:
            "Indicates the candidate's skills in enumerated array string. All fields can be null.",
        },
        {
          name: 'open_to_work',
          description:
            'Indicates if the candidate is open to work (true/false). All fields can be null.',
        },
        {
          name: 'working_experience_years',
          description:
            "Indicates the candidate's years of working experience. All fields can be null.",
        },
        {
          name: 'mothers_name',
          description: 'Name of the mother. All fields can be null.',
        },
      ],
      null,
      2 // Formatting for better readability
    )
  );
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<any>(null); // To store the result of the categorizer check
  const [status, setStatus] = useState<string>(''); // To store the status of the categorizer check
  const { getToken } = useAuth();

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    if (event.target.files) {
      setFiles(Array.from(event.target.files));
    }
  };

  const handleSubmit = async () => {
    if (files.length === 0) {
      toast({
        title: 'Error',
        description: 'Please upload at least one file.',
        variant: 'destructive',
      });
      return;
    }

    let parsedSchema;
    try {
      parsedSchema = JSON.parse(schema);
    } catch (e) {
      toast({
        title: 'Error',
        description: 'Invalid JSON schema.',
        variant: 'destructive',
      });
      return;
    }

    if (!Array.isArray(parsedSchema)) {
      toast({
        title: 'Error',
        description: 'Schema must be an array of objects.',
        variant: 'destructive',
      });
      return;
    }

    setIsLoading(true);

    const formData = new FormData();
    files.forEach((file) => formData.append('files', file));
    formData.append('schema', JSON.stringify(parsedSchema));
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');
      const response = await backendApiInstance.post(
        '/api/upload_categorizer',
        formData,
        {
          headers: {
            'Content-Type': 'multipart/form-data',
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.data.status === 'ok') {
        toast({
          title: 'Success',
          description: 'Your files have been successfully uploaded.',
        });
        setFiles([]);
        setSchema('');
        checkResult(); // Fetch results immediately after upload
      } else {
        toast({
          title: 'Error',
          description: 'Failed to upload files.',
          variant: 'destructive',
        });
      }
    } catch (error) {
      console.error('Error uploading files:', error);
      toast({
        title: 'Error',
        description: 'Something went wrong. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const checkResult = async () => {
    setIsLoading(true);
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Authentication token is required.');
      const response = await backendApiInstance.get('/api/check_categorizer', {
        headers: { Authorization: `Bearer ${token}` },
      });

      const { status, content } = response.data;
      setStatus(status);

      if (status === 'finished') {
        setResult(content);
      } else if (status === 'error') {
        toast({
          title: 'Error',
          description: 'An error occurred while processing the files.',
          variant: 'destructive',
        });
      } else if (status === 'processing') {
        toast({
          title: 'Processing',
          description:
            'Your files are still being processed. Please check again later.',
        });
      } else {
        setResult(null);
      }
    } catch (error) {
      console.error('Error fetching results:', error);
      toast({
        title: 'Error',
        description: 'Failed to fetch results. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const capitalizeFirstLetter = (str: string) => {
    return str.charAt(0).toUpperCase() + str.slice(1);
  };

  const formatResult = () => {
    if (!result) return null;

    let parsedResult;
    if (typeof result === 'string') {
      try {
        parsedResult = JSON.parse(result); // Parse the result string if it's a JSON string
      } catch (error) {
        console.error('Failed to parse result as JSON:', error);
        return <p>Error parsing result.</p>;
      }
    } else {
      parsedResult = result;
    }

    return Object.entries(parsedResult).map(([key, value]) => (
      <div
        key={key}
        className='mb-2'
      >
        <strong className='text-primary'>{capitalizeFirstLetter(key)}</strong>
        <p className='text-foreground'>
          {typeof value === 'object'
            ? JSON.stringify(value, null, 2)
            : String(value)}
        </p>
      </div>
    ));
  };
  const copyToClipboard = () => {
    if (result) {
      let parsedResult;
      if (typeof result === 'string') {
        try {
          parsedResult = JSON.parse(result); // Parse the result string if it's a JSON string
        } catch (error) {
          console.error('Failed to parse result as JSON:', error);
          toast({
            title: 'Error',
            description: 'Result is not in a valid format for copying.',
            variant: 'destructive',
          });
          return;
        }
      } else {
        parsedResult = result;
      }

      const formattedResult = Object.entries(parsedResult)
        .map(([key, value]) => `${capitalizeFirstLetter(key)}\n${value}`)
        .join('\n\n');

      navigator.clipboard
        .writeText(formattedResult)
        .then(() => {
          toast({
            title: 'Copied',
            description: 'Result copied to clipboard successfully.',
          });
        })
        .catch((error) => {
          console.error('Failed to copy to clipboard:', error);
          toast({
            title: 'Error',
            description: 'Failed to copy result to clipboard.',
            variant: 'destructive',
          });
        });
    } else {
      toast({
        title: 'Error',
        description: 'No result to copy.',
        variant: 'destructive',
      });
    }
  };

  useEffect(() => {
    const interval = setInterval(() => {
      checkResult();
    }, 10000); // 5000 milliseconds = 5 seconds

    return () => {
      clearInterval(interval); // Clear interval when the component unmounts to avoid memory leaks
    };
  }, []);

  return (
    <div className='min-h-screen flex flex-col items-center p-8'>
      <Card className='max-w-3xl w-full p-6 border border-border rounded-lg bg-card'>
        <h1 className='text-2xl font-bold mb-4'>Upload Categorizer Files</h1>

        <div className='mb-4'>
          <label className='block mb-2 font-medium text-foreground'>
            Files
          </label>
          <Input
            type='file'
            multiple
            onChange={handleFileChange}
            className='bg-input text-foreground'
            disabled={isLoading}
          />
        </div>

        <div className='mb-4'>
          <label className='block mb-2 font-medium text-foreground'>
            Schema (JSON format)
          </label>
          <Textarea
            value={schema}
            onChange={(e) => setSchema(e.target.value)}
            placeholder='Enter schema as JSON array...'
            rows={6}
            className='bg-input text-foreground'
            disabled={isLoading}
          />
        </div>

        <Button
          onClick={handleSubmit}
          className='w-full bg-primary text-primary-foreground hover:bg-primary/90'
          disabled={isLoading}
        >
          {isLoading ? 'Uploading...' : 'Submit'}
        </Button>
      </Card>

      <Card className='max-w-3xl w-full p-6 border border-border rounded-lg bg-card mt-6'>
        <h2 className='text-xl font-bold mb-4'>Categorizer Result</h2>
        {status === 'finished' ? (
          <>
            {formatResult()}
            <Button
              onClick={copyToClipboard}
              className='mt-4 bg-primary text-primary-foreground hover:bg-primary/90'
            >
              Copy Result
            </Button>
          </>
        ) : (
          <p className='text-foreground'>
            {status === 'processing'
              ? 'Processing files...'
              : 'No results available yet. Please upload files to categorize.'}
          </p>
        )}
      </Card>
    </div>
  );
};

export default CategorizerPage;
