import { useEffect, useState } from 'react';

interface VSCodeAPI {
  postMessage: (message: any) => void;
  getState: () => any;
  setState: (state: any) => void;
}

declare global {
  function acquireVsCodeApi(): VSCodeAPI;
}

export function useVSCodeAPI(): VSCodeAPI {
  const [vscodeApi, setVSCodeApi] = useState<VSCodeAPI | null>(null);
  
  useEffect(() => {
    if (!vscodeApi) {
      try {
        const api = acquireVsCodeApi();
        setVSCodeApi(api);
      } catch (error) {
        console.error('Failed to acquire VS Code API', error);
      }
    }
  }, [vscodeApi]);

  // Return a safe version with proper typing
  return {
    postMessage: (message: any) => {
      if (vscodeApi) {
        vscodeApi.postMessage(message);
      }
    },
    getState: () => vscodeApi?.getState() || {},
    setState: (state: any) => {
      if (vscodeApi) {
        vscodeApi.setState(state);
      }
    }
  };
}