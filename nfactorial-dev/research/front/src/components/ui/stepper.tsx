import React from 'react';
import { cn } from '@/lib/utils';

interface StepperProps extends React.HTMLAttributes<HTMLDivElement> {
  activeStep: number;
  children: React.ReactNode;
}

export function Stepper({
  activeStep,
  children,
  className,
  ...props
}: StepperProps) {
  const steps = React.Children.toArray(children);

  return (
    <div
      className={cn('w-full flex items-center justify-between', className)}
      {...props}
    >
      {steps.map((step, index) => (
        <React.Fragment key={index}>
          {step}
          {index < steps.length - 1 && (
            <div className='flex-1 h-0.5 bg-gray-200 mx-2'>
              <div
                className='h-full bg-primary transition-all'
                style={{
                  width: activeStep > index ? '100%' : '0%',
                }}
              />
            </div>
          )}
        </React.Fragment>
      ))}
    </div>
  );
}

interface StepProps {
  title: string;
  description?: string;
  completed?: boolean;
}

export function Step({ title, description }: StepProps) {
  return (
    <div className='flex flex-col items-center'>
      <div className='w-8 h-8 rounded-full border border-primary flex items-center justify-center'>
        <span className='text-sm font-medium text-primary'>{title[0]}</span>
      </div>
      {title && <div className='mt-2 text-xs font-medium'>{title}</div>}
      {description && (
        <div className='mt-1 text-xs text-muted-foreground'>{description}</div>
      )}
    </div>
  );
}
