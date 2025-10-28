import React, { useState } from 'react';
import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkBreaks from 'remark-breaks';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import rehypeStringify from 'rehype-stringify';
import 'katex/dist/katex.min.css';

import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { a11yDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { CheckIcon, ClipboardIcon } from 'lucide-react';

const MarkdownRenderer = ({ content }: { content: string }) => (
  <Markdown
    remarkPlugins={[remarkGfm, remarkBreaks, remarkMath]}
    rehypePlugins={[rehypeKatex, rehypeStringify]}
    components={{
      p({ children, ...rest }) {
        if (typeof children === 'string') {
          return (
            <>
              {children.split('\n\n').map((paragraph, index) => (
                <p
                  key={index}
                  className='break-words'
                  {...rest}
                >
                  {paragraph.split('\n').map((line, lineIndex) => (
                    <React.Fragment key={lineIndex}>
                      {line}
                      {lineIndex !== paragraph.split('\n').length - 1 && <br />}
                    </React.Fragment>
                  ))}
                </p>
              ))}
            </>
          );
        }
        return (
          <p
            className='mb-6 break-words'
            {...rest}
          >
            {children}
          </p>
        );
      },
      a({ children, ...rest }) {
        return (
          <a
            target='_blank'
            rel='noopener noreferrer'
            className='text-blue-500 hover:underline'
            {...rest}
          >
            {children}
          </a>
        );
      },
      // Fixed code block rendering
      // For code blocks
      code({ className, children, ...props }) {
        const match = /language-(\w+)/.exec(className || '');
        const language = match ? match[1] : '';
        const isCodeBlock = className?.includes('language-');

        // Create a separate component for the copy functionality
        const CopyButton = () => {
          const copyCode = () => {
            const code = String(children).replace(/\n$/, '');
            navigator.clipboard.writeText(code);

            // Show a temporary tooltip or notification instead
            const button = document.activeElement;
            if (button instanceof HTMLElement) {
              const originalTitle = button.getAttribute('title');
              button.setAttribute('title', 'Copied!');
              setTimeout(() => {
                button.setAttribute('title', originalTitle || 'Copy code');
              }, 2000);
            }
          };

          return (
            <button
              onClick={copyCode}
              className='p-1.5 rounded-md bg-gray-800 hover:bg-gray-700 text-gray-300 transition-colors'
              title='Copy code'
            >
              <ClipboardIcon className='h-4 w-4' />
            </button>
          );
        };

        if (isCodeBlock) {
          return (
            <div className='group relative overflow-hidden rounded-md bg-gray-900 border border-gray-700'>
              <div className='absolute right-2 top-2 z-10 opacity-0 group-hover:opacity-100 transition-opacity'>
                <CopyButton />
              </div>
              {
                //@ts-ignore
                <SyntaxHighlighter
                  language={language}
                  style={a11yDark}
                  customStyle={{
                    margin: 0,
                    background: '#1e2939',
                    fontSize: '0.9em',
                    maxWidth: '100%',
                  }}
                  codeTagProps={{
                    style: {
                      fontFamily:
                        'Menlo, Monaco, Consolas, "Courier New", monospace',
                    },
                  }}
                  showLineNumbers={language !== ''}
                  lineNumberStyle={{ color: '#4a5568' }}
                >
                  {String(children).replace(/\n$/, '')}
                </SyntaxHighlighter>
              }
            </div>
          );
        }

        // For inline code
        return (
          <code
            className='bg-gray-800 text-blue-300 px-1 py-0.5 rounded font-mono text-sm'
            {...props}
          >
            {children}
          </code>
        );
      },
      // For pre tags that might wrap code blocks
      pre({ children, ...props }) {
        return (
          <pre
            className='overflow-auto max-w-full mb-6 rounded-md'
            {...props}
          >
            {children}
          </pre>
        );
      },
      ol({ children, ...rest }) {
        return (
          <ol
            className='pl-5 mb-6 list-decimal'
            {...rest}
          >
            {children}
          </ol>
        );
      },
      ul({ children, ...rest }) {
        return (
          <ul
            className='pl-5 mb-6 list-disc'
            {...rest}
          >
            {children}
          </ul>
        );
      },
      li({ children, ...rest }) {
        return (
          <li
            className='ml-1 mb-2'
            {...rest}
          >
            {children}
          </li>
        );
      },
      h1({ children, ...rest }) {
        return (
          <h1
            className='text-3xl font-bold mb-4'
            {...rest}
          >
            {children}
          </h1>
        );
      },
      h2({ children, ...rest }) {
        return (
          <h2
            className='text-2xl font-bold mb-3'
            {...rest}
          >
            {children}
          </h2>
        );
      },
      h3({ children, ...rest }) {
        return (
          <h3
            className='text-xl font-bold mb-2'
            {...rest}
          >
            {children}
          </h3>
        );
      },
      h4({ children, ...rest }) {
        return (
          <h4
            className='text-lg font-bold mb-2'
            {...rest}
          >
            {children}
          </h4>
        );
      },
      h5({ children, ...rest }) {
        return (
          <h5
            className='text-base font-bold mb-2'
            {...rest}
          >
            {children}
          </h5>
        );
      },
      h6({ children, ...rest }) {
        return (
          <h6
            className='text-base font-bold mb-2'
            {...rest}
          >
            {children}
          </h6>
        );
      },
      blockquote({ children, ...rest }) {
        return (
          <blockquote
            className='border-l-4 border-gray-300 pl-4 py-2 mb-4 italic'
            {...rest}
          >
            {children}
          </blockquote>
        );
      },
      table({ children, ...rest }) {
        return (
          <div className='overflow-x-auto mb-6'>
            <table
              className='min-w-full border-collapse'
              {...rest}
            >
              {children}
            </table>
          </div>
        );
      },
      th({ children, ...rest }) {
        return (
          <th
            className='border border-gray-300 px-4 py-2 font-bold text-left'
            {...rest}
          >
            {children}
          </th>
        );
      },
      td({ children, ...rest }) {
        return (
          <td
            className='border border-gray-300 px-4 py-2'
            {...rest}
          >
            {children}
          </td>
        );
      },
      img({ src, alt, ...rest }) {
        return (
          <img
            src={src}
            alt={alt}
            className='max-w-full h-auto my-4'
            {...rest}
          />
        );
      },
    }}
  >
    {content}
  </Markdown>
);

export default MarkdownRenderer;
