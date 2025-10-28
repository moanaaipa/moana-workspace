'use client';

import { useState, useEffect } from 'react';

const useLoadingMessage = (loadingMessages: string[]) => {
  const [loadingMessage, setLoadingMessage] = useState<string>('');
  useEffect(() => {
    if (loadingMessages && loadingMessages.length > 0) {
      const changeLoadingMessage = () => {
        const randomIndex = Math.floor(Math.random() * loadingMessages.length);
        setLoadingMessage(loadingMessages[randomIndex]);
      };

      changeLoadingMessage();
      const intervalId = setInterval(changeLoadingMessage, 4500); // change loading message every 4.5 seconds

      return () => clearInterval(intervalId);
    }
  }, [loadingMessages]);

  return loadingMessage;
};

export default useLoadingMessage;
