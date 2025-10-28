import axios from 'axios';

export const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL;

export const GOOGLE_PICKER_API_KEY =
  process.env.NEXT_PUBLIC_GOOGLE_PICKER_API_KEY;

export const WEBSOCKET_URL = process.env.NEXT_PUBLIC_WEBSOCKET_URL;

const backendApiInstance = axios.create({
  baseURL: BACKEND_URL,
});

export default backendApiInstance;
