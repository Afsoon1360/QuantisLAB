import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Card, Col, List, Row, Space, Spin, Tabs, Typography } from 'antd';

import { fetchOpsDashboard, type OpsPayload, type OpsSection } from '../../api/dashboard';

const { Text, Title } = Typography;

const SECTIONS: { key: OpsSection; label: string }[] = [
  { key: 'reception', label: 'پذیرش و صف نمونه' },
  { key: 'management', label: 'مدیریت آزمایشگاه' },
  { key: 'instruments', label: 'عملکرد دستگاه‌ها' },
  { key: 'reports', label: 'گزارش‌ها و بهره‌وری' },
  { key: 'data-quality', label: 'کیفیت داده' },
];

function OpsPanel({ section }: { section: OpsSection }) {
  const navigate = useNavigate();
  const [data, setData] = useState<OpsPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setData(await fetchOpsDashboard(section));
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت داشبورد انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, [section]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading && !data) {
    return (
      <div style={{ textAlign: 'center', padding: 32 }}>
        <Spin />
      </div>
    );
  }

  return (
    <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
      {error ? <Alert type="error" showIcon title={error} /> : null}
      <Row gutter={[12, 12]}>
        {(data?.cards ?? []).map((card) => (
          <Col key={card.key} xs={24} sm={12} md={8} lg={6}>
            <Card size="small" hoverable onClick={() => navigate(card.href)}>
              <Text type="secondary">{card.label}</Text>
              <Title level={4} style={{ margin: '4px 0' }}>
                {card.value} <Text type="secondary">{card.unit}</Text>
              </Title>
              {card.note ? <Text type="secondary">{card.note}</Text> : null}
            </Card>
          </Col>
        ))}
      </Row>
      <List
        size="small"
        bordered
        dataSource={data?.items ?? []}
        locale={{ emptyText: 'داده‌ای برای نمایش نیست.' }}
        renderItem={(item) => (
          <List.Item
            style={{ cursor: 'pointer' }}
            onClick={() => item.href && navigate(item.href)}
          >
            <List.Item.Meta
              title={item.title}
              description={
                <Space orientation="vertical" size={0}>
                  <Text>{item.subtitle}</Text>
                  {item.meta ? <Text type="secondary">{item.meta}</Text> : null}
                </Space>
              }
            />
          </List.Item>
        )}
      />
    </Space>
  );
}

/**
 * The five management dashboards of spec §10 (026). Every number and row comes from
 * the server payload; the page never computes or invents a value.
 */
export default function ManagementDashboardsPage() {
  return (
    <div dir="rtl">
      <Title level={4} style={{ marginBottom: 4 }}>
        داشبوردهای مدیریتی
      </Title>
      <Text type="secondary">
        همهٔ اعداد از دادهٔ ثبت‌شده در دیتابیس محاسبه می‌شود؛ کارت‌ها به فهرست مقصد پیوند دارند.
      </Text>
      <Tabs
        style={{ marginTop: 12 }}
        items={SECTIONS.map((section) => ({
          key: section.key,
          label: section.label,
          children: <OpsPanel section={section.key} />,
        }))}
      />
    </div>
  );
}
