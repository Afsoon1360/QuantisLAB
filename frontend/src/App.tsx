import { Layout, Typography } from 'antd';
import ImportPage from './pages/Import/ImportPage';

const { Header, Content, Footer } = Layout;

export default function App() {
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ background: '#0F172A', color: 'white', fontWeight: 600 }}>
        QuantisLAB | کوانتیس لب
      </Header>
      <Content style={{ maxWidth: 1440, margin: '24px auto', width: '100%', padding: '0 16px' }}>
        <Typography.Title level={4} style={{ marginTop: 0 }}>
          ورود اکسل ICP-OES و پیش‌نمایش ساختاری
        </Typography.Title>
        <ImportPage />
      </Content>
      <Footer style={{ textAlign: 'center' }}>
        این صفحه فقط ساختار فایل را نشان می‌دهد؛ هیچ نتیجهٔ علمی، ارزیابی QC یا ضریبی در آن صادر
        نمی‌شود.
      </Footer>
    </Layout>
  );
}
