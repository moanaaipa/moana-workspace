import React, { useState, useEffect } from 'react';
import { Button } from './ui/button';
import { toast } from '@/hooks/use-toast';
import backendApiInstance, { GOOGLE_PICKER_API_KEY } from '@/services';
import { useAuth } from '@clerk/nextjs';
import { authenticate } from '@/services/auth-google';
import { AgentType, createAgent } from '@/services/agents';

declare global {
  interface Window {
    google: any;
    onGooglePickerLoad?: () => void;
  }
}

const OLEG_PRICE_ID =
  process.env.NODE_ENV == 'production'
    ? 'price_1Qx50HGMELJF59fV9kk6ePT2'
    : 'price_1QriQnGMELJF59fVTzw8KpXA';

const GooglePickerComponent = ({ agentId }: { agentId: string }) => {
  const [loading, setLoading] = useState(false);
  const { getToken } = useAuth();
  const [pickerLoaded, setPickerLoaded] = useState(false);

  useEffect(() => {
    if (!window.google?.picker) {
      const script = document.createElement('script');
      script.src = 'https://apis.google.com/js/api.js';
      script.async = true;
      script.onload = () => {
        window.gapi.load('picker', () => {
          setPickerLoaded(true);
        });
      };
      document.body.appendChild(script);
    } else {
      setPickerLoaded(true);
    }
  }, []);

  const getAccessToken = async (): Promise<string | null> => {
    try {
      setLoading(true);
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Please login again');

      const response = await backendApiInstance.get(`/api/google/token`, {
        headers: { Authorization: `Bearer ${token}` },
        params: { agent_id: agentId },
      });

      const data = response.data;
      return data.access_token;
    } catch (error: any) {
      if (
        error.response?.status === 404 &&
        error.response?.data?.detail === 'Google Drive integration not found'
      ) {
        const token = await getToken({
          template: 'base',
          leewayInSeconds: 300,
        });
        if (!token) throw new Error('Please login again');

        await authenticate(token, agentId, OLEG_PRICE_ID);
      } else {
        toast({
          title: 'Error',
          variant: 'destructive',
          description:
            error.response?.data?.detail?.message ||
            'Failed to get Google access token',
        });
      }
      return null;
    } finally {
      setLoading(false);
    }
  };

  const openGooglePicker = async () => {
    if (!pickerLoaded) {
      toast({
        title: 'Error',
        description: 'Google Picker is not yet loaded. Please try again.',
        variant: 'destructive',
      });
      return;
    }

    const accessToken = await getAccessToken();
    if (!accessToken) return;

    const developerKey = GOOGLE_PICKER_API_KEY;
    const view = new window.google.picker.View(
      window.google.picker.ViewId.DOCS
    );

    const picker = new window.google.picker.PickerBuilder()
      .setOAuthToken(accessToken)
      .setDeveloperKey(developerKey)
      .addView(view)
      .setCallback((data: any) => pickerCallback(data))
      .build();

    picker.setVisible(true);
  };

  const pickerCallback = (data: any) => {
    if (data.action === window.google.picker.Action.PICKED) {
      const files = data.docs.map((doc: any) => ({
        id: doc.id,
        name: doc.name || doc.title || 'Unnamed File',
        file_type: doc.type || 'unknown',
        isFolder: doc.mimeType === 'application/vnd.google-apps.folder',
      }));

      toast({
        title: 'Files Selected',
        description: `${files.length} file(s) selected from Google Drive.`,
      });

      // Send the selected files to backend
      handleFileUpload(files);
    }
  };

  const handleFileUpload = async (
    files: { id: string; name: string; file_type: string; isFolder: boolean }[]
  ) => {
    try {
      const token = await getToken({ template: 'base', leewayInSeconds: 300 });
      if (!token) throw new Error('Please login again');

      const response = await backendApiInstance.post(
        '/api/google_drive/upload',
        { files },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      toast({
        title: 'Success',
        description: `${response.data.file_count} file(s) successfully uploaded.`,
      });
    } catch (error: any) {
      toast({
        title: 'Error',
        variant: 'destructive',
        description: 'File upload failed.',
      });
    }
  };

  return (
    <Button
      onClick={openGooglePicker}
      disabled={loading}
      className='px-4 h-8 text-xs sm:text-sm'
    >
      {loading ? 'Loading...' : 'Open Google Picker'}
    </Button>
  );
};

export default GooglePickerComponent;
