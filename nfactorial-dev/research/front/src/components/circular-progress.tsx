import { FC } from 'react';

interface CircularProgressProps {
  percentage: number;
  size?: number;
  strokeWidth?: number;
}

const CircularProgress: FC<CircularProgressProps> = ({
  percentage,
  size = 40,
  strokeWidth = 4,
}) => {
  // Calculate circle properties
  const radius = (size - strokeWidth) / 2;
  const circumference = radius * 2 * Math.PI;
  const strokeDashoffset = circumference - (percentage / 100) * circumference;

  // Get color based on percentage
  const getColor = (percent: number) => {
    if (percent >= 90) return '#22C55E'; // green-500
    if (percent >= 70) return '#10B981'; // emerald-500
    if (percent >= 50) return '#3B82F6'; // blue-500
    if (percent >= 30) return '#F59E0B'; // amber-500
    return '#EF4444'; // red-500
  };

  return (
    <div className='relative inline-flex items-center justify-center'>
      <svg
        className='transform -rotate-90'
        width={size}
        height={size}
      >
        {/* Background circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          className='stroke-gray-200'
          strokeWidth={strokeWidth}
          fill='none'
        />
        {/* Progress circle */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={getColor(percentage)}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          strokeLinecap='round'
          fill='none'
          className='transition-all duration-500 ease-out'
        />
      </svg>
      {/* Percentage text */}
      <div className='absolute text-xs font-medium'>{percentage}%</div>
    </div>
  );
};

export default CircularProgress;
