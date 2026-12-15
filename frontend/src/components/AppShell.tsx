import { useMemo, useState, type ReactNode } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { Button, Layout, Menu, Space, Tag, Typography } from 'antd';
import type { MenuProps } from 'antd';
import {
  AuditOutlined,
  BarChartOutlined,
  ExperimentOutlined,
  FileTextOutlined,
  FolderOpenOutlined,
  HomeOutlined,
  LogoutOutlined,
  SettingOutlined,
  TeamOutlined,
  UserOutlined,
} from '@ant-design/icons';

import { useAuth } from './AuthContext';
import LatinText from './LatinText';

const { Header, Sider, Content, Footer } = Layout;
const { Text, Title } = Typography;

interface ShellMenuItem {
  key: string;
  label: string;
  icon: ReactNode;
  capability: string;
}

/**
 * Every item names the capability it needs; the server enforces the same matrix
 * (011 FR-003). A section the user cannot open is absent, not merely disabled.
 */
const ALL_ITEMS: ShellMenuItem[] = [
  {
    key: '/',
    label: 'داشبورد',
    icon: <HomeOutlined />,
    capability: 'import.view',
  },
  {
    key: '/samples',
    label: 'نمونه‌ها و پرونده‌ها',
    icon: <FolderOpenOutlined />,
    capability: 'samples.view',
  },
  {
    key: '/imports',
    label: 'ورودی‌ها و پیش‌نمایش',
    icon: <ExperimentOutlined />,
    capability: 'import.view',
  },
  {
    key: '/review',
    label: 'بازبینی نتایج',
    icon: <AuditOutlined />,
    capability: 'import.view',
  },
  {
    key: '/qc',
    label: 'ارزیابی‌های QC',
    icon: <BarChartOutlined />,
    capability: 'import.view',
  },
  {
    key: '/reports',
    label: 'گزارش‌ها',
    icon: <FileTextOutlined />,
    capability: 'import.view',
  },
  {
    key: '/rules',
    label: 'تنظیمات قواعد',
    icon: <SettingOutlined />,
    capability: 'rules.approve',
  },
  {
    key: '/dashboards',
    label: 'داشبوردهای مدیریتی',
    icon: <BarChartOutlined />,
    capability: 'results.approve',
  },
  {
    key: '/accounts',
    label: 'کاربران و نقش‌ها',
    icon: <TeamOutlined />,
    capability: 'accounts.manage',
  },
];

function selectedKey(pathname: string): string {
  if (pathname === '/') {
    return '/';
  }
  const match = ALL_ITEMS.filter(
    (item) => item.key !== '/' && pathname.startsWith(item.key),
  ).sort((a, b) => b.key.length - a.key.length)[0];
  return match?.key ?? '/';
}

export default function AppShell() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [signingOut, setSigningOut] = useState(false);

  const items: MenuProps['items'] = useMemo(() => {
    const capabilities = new Set(user?.capabilities ?? []);
    return ALL_ITEMS.filter((item) => capabilities.has(item.capability)).map((item) => ({
      key: item.key,
      icon: item.icon,
      label: item.label,
    }));
  }, [user]);

  const handleSignOut = async () => {
    setSigningOut(true);
    try {
      await signOut();
      navigate('/login', { replace: true });
    } finally {
      setSigningOut(false);
    }
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 16,
          paddingInline: 20,
        }}
      >
        <Link to="/" style={{ color: '#FFFFFF', textDecoration: 'none' }}>
          <Title level={4} style={{ color: '#FFFFFF', margin: 0, fontWeight: 600 }}>
            QuantisLAB | کوانتیس لب
          </Title>
        </Link>
        <Space size="middle">
          <Space size={4} style={{ color: '#C7D2FE' }}>
            <UserOutlined />
            <LatinText>{user?.username}</LatinText>
          </Space>
          {(user?.role_labels ?? []).map((label) => (
            <Tag key={label} color="blue">
              {label}
            </Tag>
          ))}
          <Button
            size="small"
            icon={<LogoutOutlined />}
            loading={signingOut}
            onClick={() => void handleSignOut()}
          >
            خروج
          </Button>
        </Space>
      </Header>

      <Layout>
        <Sider width={232} breakpoint="lg" collapsedWidth={0} theme="dark">
          <Menu
            theme="dark"
            mode="inline"
            selectedKeys={[selectedKey(location.pathname)]}
            items={items}
            onClick={({ key }) => navigate(key)}
            style={{ paddingTop: 8 }}
          />
        </Sider>
        <Content style={{ padding: '24px 20px', maxWidth: 1440, width: '100%', margin: '0 auto' }}>
          <Outlet />
        </Content>
      </Layout>

      <Footer style={{ textAlign: 'center' }}>
        <Text type="secondary">
          این سامانه برای استفادهٔ داخلی آزمایشگاه است؛ هیچ محاسبهٔ علمی بدون نسخهٔ مصوب قاعده انجام
          نمی‌شود.
        </Text>
      </Footer>
    </Layout>
  );
}
