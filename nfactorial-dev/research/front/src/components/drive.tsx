import React, { useState, useEffect } from 'react';
import { Button } from './ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { toast } from '@/hooks/use-toast';
import { BACKEND_URL, GOOGLE_PICKER_API_KEY } from '@/services';
import { Cloud } from 'lucide-react';
import { useAuth } from '@clerk/nextjs';

declare global {
  interface Window {
    google: any;
    gapi: any;
  }
}

const GoogleDriveDialog = (agentId: any) => {
  const [gapiLoaded, setGapiLoaded] = useState(false);
  const [oauthToken, setOauthToken] = useState<string | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [pickerVisible, setPickerVisible] = useState(false);
  const { getToken } = useAuth();

  // Load Google API script
  const loadGapi = () => {
    if (!window.gapi) {
      const script = document.createElement('script');
      script.src = 'https://apis.google.com/js/api.js';
      script.onload = () => {
        window.gapi.load('client:picker', () => setGapiLoaded(true));
      };
      document.body.appendChild(script);
    } else {
      window.gapi.load('client:picker', () => setGapiLoaded(true));
    }
  };

  useEffect(() => {
    loadGapi();
    const token = localStorage.getItem('oauthToken');
    if (token) {
      setOauthToken(token);
    }
  }, []);

  // Close dialog when picker becomes visible
  useEffect(() => {
    if (pickerVisible) {
      setIsOpen(false);
    }
  }, [pickerVisible]);

  const authenticate = async () => {
    try {
      const currentPath = window.location.pathname;
      const stateData = { redirect: currentPath };
      const state = encodeURIComponent(JSON.stringify(stateData));
      const response = await fetch(
        `${BACKEND_URL}/api/google_calls/auth?state=${state}`
      );
      const data = await response.json();

      if (data.auth_url) {
        window.location.href = data.auth_url;
      } else {
        throw new Error('Failed to get authentication URL');
      }
    } catch (error) {
      console.error('Authentication error:', error);
      toast({
        title: 'Authentication Failed',
        description: 'Could not authenticate with Google.',
      });
    }
  };

  const isTokenValid = async (oauth_token: string) => {
    try {
      // Use Google OAuth tokeninfo endpoint to validate
      const response = await fetch(
        `https://www.googleapis.com/oauth2/v3/tokeninfo?access_token=${oauth_token}`
      );
      return response.ok; // Returns true if the token is valid
    } catch (error) {
      console.error('Error validating token:', error);
      return false; // Treat as invalid if there’s an error
    }
  };

  const handleInvalidToken = () => {
    localStorage.removeItem('oauthToken'); // Remove the token
    localStorage.removeItem('expiryTime'); // Optional: Remove expiry time too
    console.log('Access token removed. User needs to reauthorize.');
    toast({
      title: 'Authentication is expired',
      description: 'Authorize via Google again.',
    });
    setOauthToken(null);
  };

  const sendFilesToBackend = async (
    files: { id: string; name: string; file_type: string; isFolder: boolean }[],
    accessToken: any
  ) => {
    try {
      const clerkToken = await getToken();
      if (!clerkToken) throw new Error('Authentication token is required.');

      const response = await fetch(
        BACKEND_URL + '/api/calls/google-drive/upload',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${clerkToken}`,
          },
          body: JSON.stringify({ files, accessToken, agentId }),
        }
      );

      if (response.ok) {
        const result = await response.json();
        toast({
          title: 'Success',
          description: 'You files uploaded, please do not close this window.',
        });
      } else {
        const error = await response.json();
        console.error('Error sending files to backend:', error);
        toast({
          title: 'Upload Failed',
          description: error.detail || 'Failed to send files to backend.',
          variant: 'destructive',
        });
      }
    } catch (error) {
      console.error('Error:', error);
      toast({
        title: 'Upload Failed',
        description: 'An error occurred while sending files to the backend.',
        variant: 'destructive',
      });
    }
  };
  const ensureValidToken = async () => {
    const token = localStorage.getItem('oauthToken');
    if (!token) {
      console.log('No token found. User needs to authorize.');
      return false;
    }

    const valid = await isTokenValid(token);
    if (!valid) {
      handleInvalidToken(); // Remove the invalid token
      return false;
    }

    return true; // Token is valid
  };
  const openPicker = async () => {
    const tokenValid = await ensureValidToken();
    if (!tokenValid) {
      console.log('User needs to reauthorize.');
      return;
    }

    if (!gapiLoaded || !oauthToken) {
      toast({
        title: 'Google Picker Not Ready',
        description: 'Ensure you are authenticated and the API is loaded.',
      });
      return;
    }

    setPickerVisible(true);

    // Define MIME types for audio and video files
    const mediaView = new window.google.picker.DocsView()
      .setIncludeFolders(true) // Allow folder navigation
      .setSelectFolderEnabled(false) // Disable folder selection
      .setMimeTypes(
        'video/mp4,video/webm,video/quicktime,video/x-msvideo,video/x-matroska,video/mpeg,' +
          'audio/mpeg,audio/wav,audio/ogg,audio/midi,audio/x-midi,audio/aac,audio/webm'
      );

    const picker = new window.google.picker.PickerBuilder()
      .addView(mediaView)
      .enableFeature(window.google.picker.Feature.MULTISELECT_ENABLED)
      .setOAuthToken(oauthToken)
      .setDeveloperKey(GOOGLE_PICKER_API_KEY)
      .setCallback(
        (data: {
          action: string;
          docs: { name: string; id: string; mimeType: string }[];
        }) => {
          setPickerVisible(false);
          if (data.action === 'picked') {
            const files = data.docs.map((file) => ({
              id: file.id,
              name: file.name,
              file_type: file.mimeType,
              isFolder: file.mimeType === 'application/vnd.google-apps.folder',
            }));

            // Filter out unsupported file types (should be redundant due to picker settings, but keeping as safety)
            const supportedFiles = files.filter((file) => {
              const mimeType = file.file_type.toLowerCase();
              return (
                mimeType.startsWith('video/') || mimeType.startsWith('audio/')
              );
            });

            if (supportedFiles.length === 0) {
              toast({
                title: 'No supported files',
                description: 'Please select audio or video files only.',
                variant: 'destructive',
              });
              return;
            }

            toast({
              title: 'Files Selected',
              description: `You selected ${supportedFiles.length} file(s).`,
            });
            sendFilesToBackend(supportedFiles, oauthToken);
          } else if (data.action === 'cancel') {
            console.log('Picker canceled.');
          }
        }
      )
      .build();

    picker.setVisible(true);
  };

  const handleButtonClick = () => {
    if (oauthToken) {
      openPicker();
    } else {
      authenticate();
    }
  };

  return (
    <Dialog
      open={isOpen && !pickerVisible}
      onOpenChange={setIsOpen}
    >
      <DialogTrigger asChild>
        <Button
          variant='outline'
          size='sm'
          className='flex items-center gap-2'
        >
          <Cloud className='h-4 w-4' />
          <span className='hidden sm:inline'>Drive</span>
        </Button>
      </DialogTrigger>
      <DialogContent className='sm:max-w-md'>
        <DialogHeader>
          <DialogTitle>Google Drive Integration</DialogTitle>
          <DialogDescription>
            {oauthToken
              ? 'Select files from your Google Drive to include in the conversation.'
              : 'Connect your Google Drive account to access your files.'}
          </DialogDescription>
        </DialogHeader>
        <div className='flex justify-center py-4'>
          <Button
            onClick={handleButtonClick}
            className='w-full sm:w-auto'
          >
            {oauthToken ? 'Select Files from Drive' : 'Connect Google Drive'}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default GoogleDriveDialog;
