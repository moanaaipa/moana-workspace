'use client';

import * as React from 'react';
import { X, FileText, Globe, ArrowRight, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Separator } from './ui/separator';

import FileUpload from './file-upload';
import PasteUrlInput from './paste-url-input';
import DeleteSourcesButton from './delete-sources-button';
import { AgentType } from '@/services/agents';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './ui/select';
import { Card, CardHeader, CardTitle, CardContent } from './ui/card';
import { truncateFileName, truncateLink } from '@/lib/utils';

interface FileComponentProps {
  file: File;
  onRemove: () => void;
}

const FileComponent: React.FC<FileComponentProps> = ({ file, onRemove }) => {
  const maxWidth = 128;

  const truncatedName = truncateFileName(file.name, maxWidth, maxWidth - 44);
  return (
    <div
      className={`flex items-center gap-2 bg-[#25262B] px-3 py-1.5 rounded-full max-w-[${maxWidth}px]`}
    >
      <div className='h-4 w-4 flex items-center justify-center flex-shrink-0'>
        <FileText className='h-4 w-4 text-yellow-400' />
      </div>
      <span
        className='text-sm text-[#C1C2C5] truncate relative'
        style={{ maxWidth: `${maxWidth - 44}px` }}
        title={file.name}
      >
        {truncatedName}
      </span>
      <button
        className='text-[#909296] hover:text-white'
        onClick={onRemove}
      >
        <X className='h-4 w-4' />
      </button>
    </div>
  );
};

interface LinkComponentProps {
  link: string;
  onRemove: () => void;
}

const LinkComponent: React.FC<LinkComponentProps> = ({ link, onRemove }) => {
  const maxWidth = 128;

  const cleanLink = link.replace(/^(https?:\/\/)?(www\.)?/, '');
  const truncatedLink = truncateLink(cleanLink, maxWidth);

  return (
    <div
      className={`flex items-center gap-2 bg-[#25262B] px-3 py-1.5 rounded-full max-w-[${maxWidth}px]`}
    >
      <div className='h-4 w-4 flex items-center justify-center flex-shrink-0'>
        <Globe className='h-4 w-4 text-teal-300' />
      </div>
      <span
        className='text-sm text-[#C1C2C5] truncate relative'
        style={{ maxWidth: `${maxWidth - 44}px` }}
        title={link}
      >
        {truncatedLink}
      </span>
      <button
        className='text-[#909296] hover:text-white'
        onClick={onRemove}
      >
        <X className='h-4 w-4' />
      </button>
    </div>
  );
};

interface UploadFormProps {
  files: File[];
  setFiles: React.Dispatch<React.SetStateAction<File[]>>;
  links: string[];
  setLinks: React.Dispatch<React.SetStateAction<string[]>>;
  handleUpload: () => Promise<void>;
  agentCreating?: boolean;
  agentType?: AgentType;
}

export default function UploadForm({
  files,
  setFiles,
  links,
  setLinks,
  handleUpload,
  agentCreating,
  agentType,
}: UploadFormProps) {
  return (
    <div className='w-full max-w-5xl mx-auto p-6 rounded-lg bg-[#141517]'>
      {/* Title */}
      <h1 className='text-2xl md:text-3xl font-bold text-white mb-6 text-center mt-12 md:mt-0'>
        Upload your own files and links
      </h1>
      {/* Upload Section */}
      <div className='grid grid-cols-1 md:grid-cols-2 gap-4'>
        {/* File Upload */}
        <div className='md:col-span-1'>
          <FileUpload
            files={files}
            setFiles={setFiles}
          />
        </div>

        {/* URL Input */}
        <div className='md:col-span-1'>
          <PasteUrlInput
            links={links}
            setLinks={setLinks}
          />
        </div>
      </div>

      <Separator className='my-4 bg-[#25262B]' />
      {/* Sources Section */}
      {files.length + links.length > 0 && (
        <div className='flex flex-col gap-4'>
          <div className='flex justify-between items-center'>
            <h2 className='text-[#909296] text-xl'>
              Sources ({files.length + links.length})
            </h2>
            <DeleteSourcesButton
              setFiles={setFiles}
              setLinks={setLinks}
            />
          </div>

          {/* Files Section */}
          {files.length > 0 && (
            <div className='space-y-2'>
              {links.length > 0 && (
                <h3 className='text-[#909296] text-sm'>
                  Files ({files.length})
                </h3>
              )}
              <div className='relative'>
                <div className='flex flex-wrap gap-2 max-h-[10rem] overflow-y-auto relative'>
                  {files.map((file, index) => (
                    <FileComponent
                      key={index}
                      file={file}
                      onRemove={() => {
                        setFiles(files.filter((_, i) => i !== index));
                      }}
                    />
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Links Section */}
          {links.length > 0 && (
            <div className='space-y-2'>
              {files.length > 0 && (
                <h3 className='text-[#909296] text-sm z-10'>
                  Links ({links.length})
                </h3>
              )}
              <div className='relative'>
                <div className='flex flex-wrap gap-2 max-h-[10rem] overflow-y-scroll relative'>
                  {links.map((link, index) => (
                    <LinkComponent
                      key={index}
                      link={link}
                      onRemove={() => {
                        setLinks(links.filter((_, i) => i !== index));
                      }}
                    />
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
      {/* Separator */}
      {files.length + links.length > 0 && (
        <Separator className='my-4 bg-[#25262B]' />
      )}
      {/* Footer */}
      <div className='flex flex-col md:flex-row gap-4 justify-end'>
        <h4 className='text-sm md:text-base text-center md:text-left md:w-3/4'>
          <span className='text-[#5C5F66]'>
            No training on user data. Encrypted in transit and at rest.
          </span>
        </h4>
        <div className='w-full md:w-1/2 flex justify-center md:justify-end'>
          <Button
            className='flex items-center gap-2 w-full md:w-auto'
            onClick={handleUpload}
            disabled={
              agentCreating || (files.length === 0 && links.length === 0)
            }
          >
            {agentCreating ? (
              <>
                <Loader2 className='h-4 w-4 animate-spin' />
                <span>Processing...</span>
              </>
            ) : (
              <>
                <span>Proceed</span>
                <ArrowRight className='h-4 w-4' />
              </>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
