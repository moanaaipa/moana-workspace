'use client';

import React from 'react';
import LaTeXRenderer from './LaTeXRenderer';

// Sample page using the LaTeX component
const MathPage: React.FC = () => {
  // Examples of different LaTeX equations
  const equations = {
    quadratic: 'x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}',
    euler: 'e^{i\\pi} + 1 = 0',
    gaussian:
      '\\frac{1}{\\sigma\\sqrt{2\\pi}}e^{-\\frac{1}{2}\\left(\\frac{x-\\mu}{\\sigma}\\right)^2}',
    matrix: '\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}',
  };

  return (
    <div className='container mx-auto py-8 px-4'>
      <h1 className='text-3xl font-bold mb-8'>Mathematics with LaTeX</h1>

      <div className='grid grid-cols-1 md:grid-cols-2 gap-6'>
        {/* Default editable component */}
        <LaTeXRenderer
          content={equations.quadratic}
          defaultContent={equations.quadratic}
          isEditable={true}
          displayMode='both'
        />

        {/* Read-only component with block display */}
        <LaTeXRenderer
          content={equations.euler}
          isEditable={false}
          displayMode='block'
        />

        {/* Inline-only component */}
        <LaTeXRenderer
          content={equations.gaussian}
          displayMode='inline'
          isEditable={true}
        />

        {/* Matrix example with custom styling */}
        <LaTeXRenderer
          content={equations.matrix}
          displayMode='block'
          className='bg-blue-50 dark:bg-blue-900 border-blue-200 dark:border-blue-800'
        />
      </div>
    </div>
  );
};

export default MathPage;
