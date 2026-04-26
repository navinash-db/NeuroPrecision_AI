import axios from 'axios';
import { decryptPayload } from '../utils/security';

const api = axios.create({
  baseURL: 'http://localhost:8000',
});

// Response Interceptor to handle Decryption
api.interceptors.response.use(
  (response) => {
    // If the backend sent an encrypted payload, decrypt it
    if (response.data && response.data.locked) {
      response.data = decryptPayload(response.data);
    }
    return response;
  },
  (error) => {
    return Promise.reject(error);
  }
);

export default api;
