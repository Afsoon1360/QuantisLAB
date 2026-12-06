import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Alert, Button, Card, Form, Input, Layout, Space, Typography } from 'antd';
import { LockOutlined, UserOutlined } from '@ant-design/icons';

import { useAuth } from '../components/AuthContext';

const { Content } = Layout;
const { Text, Title } = Typography;

interface LoginForm {
  username: string;
  password: string;
}

/**
 * Sign-in page (011 US1). The password is only sent to the server inside the POST body;
 * the answer never says whether a name exists, and the form keeps the user's typed name
 * after a failure.
 */
export default function LoginPage() {
  const { user, loading, signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const from = (location.state as { from?: string } | null)?.from ?? '/imports';

  useEffect(() => {
    if (user) {
      navigate(from, { replace: true });
    }
  }, [user, from, navigate]);

  const onFinish = async (values: LoginForm) => {
    setSubmitting(true);
    setError(null);
    try {
      await signIn(values.username.trim(), values.password);
      navigate(from, { replace: true });
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'ورود انجام نشد.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Content
        style={{
          display: 'grid',
          placeItems: 'center',
          padding: 24,
          background: 'linear-gradient(160deg, #0F172A 0%, #1E3A8A 100%)',
        }}
      >
        <Card style={{ width: '100%', maxWidth: 400 }} variant="outlined">
          <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
            <div style={{ textAlign: 'center' }}>
              <Title level={3} style={{ marginBottom: 4 }}>
                QuantisLAB | کوانتیس لب
              </Title>
              <Text type="secondary">برای ورود، نام کاربری سازمانی خود را وارد کنید.</Text>
            </div>

            {error && <Alert type="error" showIcon closable title={error} onClose={() => setError(null)} />}

            <Form<LoginForm> layout="vertical" onFinish={(values) => void onFinish(values)} requiredMark={false}>
              <Form.Item
                name="username"
                label="نام کاربری"
                rules={[{ required: true, message: 'نام کاربری را وارد کنید.' }]}
              >
                <Input
                  prefix={<UserOutlined />}
                  autoComplete="username"
                  autoFocus
                  disabled={loading || submitting}
                  size="large"
                />
              </Form.Item>
              <Form.Item
                name="password"
                label="گذرواژه"
                rules={[{ required: true, message: 'گذرواژه را وارد کنید.' }]}
              >
                <Input.Password
                  prefix={<LockOutlined />}
                  autoComplete="current-password"
                  disabled={loading || submitting}
                  size="large"
                />
              </Form.Item>
              <Button type="primary" htmlType="submit" block size="large" loading={submitting}>
                ورود
              </Button>
            </Form>

            <Text type="secondary" style={{ fontSize: 12, textAlign: 'center' }}>
              دسترسی هر کاربر با نقش تعیین‌شده در سامانه کنترل می‌شود. در صورت فراموشی گذرواژه با مدیر
              سامانه تماس بگیرید.
            </Text>
          </Space>
        </Card>
      </Content>
    </Layout>
  );
}
