declare module 'react-plotly.js' {
  import * as React from 'react';

  export interface PlotParams {
    data: any[]; // Plotly data array
    layout?: any; // Plotly layout
    config?: any; // Plotly config
    style?: React.CSSProperties; // Optional style
    className?: string; // Optional CSS class
    onInitialized?: (figure: any, graphDiv: any) => void; // Event callback
    onUpdate?: (figure: any, graphDiv: any) => void; // Event callback
    onPurge?: (graphDiv: any) => void; // Event callback
    onError?: (err: any) => void; // Event callback
    debug?: boolean; // Debug mode
    divId?: string; // Div ID
    useResizeHandler?: boolean; // Enable resize handling
  }

  const Plot: React.FC<PlotParams>;
  export default Plot;
}
