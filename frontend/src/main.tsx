import React from 'react';
import { createRoot } from 'react-dom/client';
import { ConfigProvider } from 'antd';
import faIR from 'antd/locale/fa_IR';
import '@fontsource/vazirmatn/400.css';
import '@fontsource/vazirmatn/600.css';
import './style.css';
import App from './App';
import theme from './theme';

createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ConfigProvider direction="rtl" locale={faIR} theme={theme}>
      <App />
    </ConfigProvider>
  </React.StrictMode>,
);
