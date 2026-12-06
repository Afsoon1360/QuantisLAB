import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Alert, Button, Space, Spin, Typography } from 'antd';
import { ReloadOutlined } from '@ant-design/icons';

import {
  fetchDashboardSummary,
  fetchPendingQueues,
  type DashboardSummary,
  type PendingPayload,
} from '../../api/dashboard';
import { formatDateTime } from '../../utils/format';
import PendingQueue from './PendingQueue';
import QcTrendChart from './QcTrendChart';
import SummaryCards from './SummaryCards';

const { Text, Title } = Typography;

/**
 * First dashboard (014 US1/US2). The numbers are read from the server summary; the
 * page never aggregates rows in the browser.
 */
export default function DashboardPage() {
  const navigate = useNavigate();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [pending, setPending] = useState<PendingPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [summaryData, pendingData] = await Promise.all([
        fetchDashboardSummary(),
        fetchPendingQueues(),
      ]);
      setSummary(summaryData);
      setPending(pendingData);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت داشبورد انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const openCard = (href: string) => {
    if (href.startsWith('#')) {
      document.getElementById(href.slice(1))?.scrollIntoView({ behavior: 'smooth' });
      return;
    }
    navigate(href);
  };

  return (
    <div dir="rtl">
      <Space
        style={{ width: '100%', justifyContent: 'space-between', alignItems: 'flex-start' }}
        wrap
      >
        <div>
          <Title level={4} style={{ marginBottom: 0 }}>
            داشبورد
          </Title>
          <Text type="secondary">
            همهٔ اعداد از دادهٔ ثبت‌شده در دیتابیس محاسبه می‌شود
            {summary ? ` — آخرین به‌روزرسانی: ${formatDateTime(summary.generated_at)}` : ''}
          </Text>
        </div>
        <Button icon={<ReloadOutlined />} onClick={() => void load()} loading={loading}>
          تازه‌سازی
        </Button>
      </Space>

      {error ? (
        <Alert style={{ marginTop: 12 }} type="error" showIcon title={error} />
      ) : null}

      <div style={{ marginTop: 16 }}>
        {loading && !summary ? (
          <div style={{ textAlign: 'center', padding: 32 }}>
            <Spin />
          </div>
        ) : (
          <SummaryCards cards={summary?.cards ?? []} loading={loading} onOpen={openCard} />
        )}
      </div>

      <QcTrendChart />

      <div id="pending-queue" style={{ marginTop: 24 }}>
        <PendingQueue queues={pending?.queues ?? []} />
      </div>
    </div>
  );
}
