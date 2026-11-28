import { Alert, Card, Layout, Typography } from 'antd';
const { Header, Content } = Layout;
export default function App() {
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ background: '#0F172A', color: 'white', fontWeight: 600 }}>QuantisLAB | کوانتیس لب</Header>
      <Content style={{ maxWidth: 960, margin: '40px auto', width: '100%', padding: 16 }}>
        <Card title="محیط اولیه توسعه آماده است">
          <Typography.Paragraph>این صفحه فقط اسکلت اولیه React و Ant Design است؛ سامانه آزمایشگاهی هنوز پیاده‌سازی نشده است.</Typography.Paragraph>
          <Alert type="info" showIcon message="توسعه را بر اساس سند نسخه ۲.۱ و دستورالعمل‌های AGENTS.md آغاز کنید. هیچ نتیجه علمی نمونه‌ای از این صفحه قابل صدور نیست." />
        </Card>
      </Content>
    </Layout>
  );
}
