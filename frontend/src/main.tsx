import React from 'react';
import { createRoot } from 'react-dom/client';
import { ConfigProvider } from 'antd';
import faIR from 'antd/locale/fa_IR';
import '@fontsource/vazirmatn/400.css';
import '@fontsource/vazirmatn/600.css';
import './style.css';
import App from './App';

createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ConfigProvider direction="rtl" locale={faIR} theme={{ token: { colorPrimary: '#315AE8', fontFamily: 'Vazirmatn, sans-serif' } }}>
      <App />
    </ConfigProvider>
  </React.StrictMode>,
);
