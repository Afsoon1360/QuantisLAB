import { BrowserRouter, Link, Navigate, Route, Routes } from 'react-router-dom';
import { Layout, Typography } from 'antd';
import ImportFileList from './pages/imports/ImportFileList';
import ImportPreview from './pages/imports/ImportPreview';

const { Header, Content, Footer } = Layout;
const { Text } = Typography;

function Shell() {
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header
        style={{
          background: '#0F172A',
          color: 'white',
          fontWeight: 600,
          display: 'flex',
          alignItems: 'center',
          gap: 16,
        }}
      >
        <span>QuantisLAB | کوانتیس لب</span>
        <Link to="/imports" style={{ color: '#C7D2FE', fontSize: 13, fontWeight: 400 }}>
          پیش‌نمایش ساختاری ورودی‌ها
        </Link>
      </Header>
      <Content style={{ maxWidth: 1440, margin: '24px auto', width: '100%', padding: '0 16px' }}>
        <Routes>
          <Route path="/" element={<Navigate to="/imports" replace />} />
          <Route path="/imports" element={<ImportFileList />} />
          <Route path="/imports/:id" element={<ImportPreview />} />
          <Route path="*" element={<Navigate to="/imports" replace />} />
        </Routes>
      </Content>
      <Footer style={{ textAlign: 'center' }}>
        <Text type="secondary">
          این رابط فقط ساختار فایل را نشان می‌دهد؛ هیچ نتیجهٔ علمی، ارزیابی QC یا ضریبی در آن صادر
          نمی‌شود.
        </Text>
      </Footer>
    </Layout>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Shell />
    </BrowserRouter>
  );
}
