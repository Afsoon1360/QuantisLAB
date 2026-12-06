import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Card, Empty, Select, Space, Spin, Tag, Typography } from 'antd';

import { fetchQcTrend, type QcTrendPayload, type QcTrendPoint } from '../../api/dashboard';
import { formatDateTime } from '../../utils/format';

const { Text, Title } = Typography;

const STATUS_COLORS: Record<string, string> = {
  accepted: 'green',
  rejected: 'red',
  needs_review: 'orange',
  undefined_rule: 'default',
  unknown: 'default',
};

interface ChartRow {
  label: string;
  value: number | null;
  status: string;
  statusLabel: string;
}

function toRow(point: QcTrendPoint): ChartRow {
  return {
    label: formatDateTime(point.created_at),
    value: point.value === null ? null : Number(point.value),
    status: point.status,
    statusLabel: point.status_label,
  };
}

/**
 * QC trend of one element (014 US2). Only recorded evaluations are drawn: an element
 * without rows shows a Persian empty state instead of a fabricated zero line.
 */
export default function QcTrendChart() {
  const [element, setElement] = useState<string | null>(null);
  const [payload, setPayload] = useState<QcTrendPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (selected: string | null) => {
    setLoading(true);
    try {
      const data = await fetchQcTrend(selected ?? undefined);
      setPayload(data);
      setElement((current) => current ?? data.elements[0] ?? null);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت روند QC انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load(element);
    // The element is refreshed from the response once, then chosen by the user.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const rows = useMemo(() => (payload?.points ?? []).map(toRow), [payload]);
  const drawable = rows.filter((row) => row.value !== null);

  return (
    <Card
      style={{ marginTop: 16 }}
      title={
        <Space>
          <Title level={5} style={{ margin: 0 }}>
            روند QC
          </Title>
          <Text type="secondary" style={{ fontSize: 12 }}>
            فقط ارزیابی‌های ثبت‌شده؛ هیچ نقطهٔ ساختگی رسم نمی‌شود
          </Text>
        </Space>
      }
      extra={
        <Select
          style={{ width: 200 }}
          placeholder="انتخاب عنصر"
          value={element ?? undefined}
          loading={loading}
          options={(payload?.elements ?? []).map((value) => ({ value, label: value }))}
          notFoundContent="ارزیابی QC ثبت نشده است."
          onChange={(value) => {
            setElement(value);
            void load(value);
          }}
        />
      }
    >
      {error ? (
        <Text type="danger">{error}</Text>
      ) : loading && !payload ? (
        <div style={{ textAlign: 'center', padding: 24 }}>
          <Spin />
        </div>
      ) : drawable.length === 0 ? (
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description={
            element
              ? 'برای این عنصر دادهٔ QC ثبت نشده است.'
              : 'هیچ ارزیابی QC ثبت نشده است.'
          }
        />
      ) : (
        <div dir="ltr" style={{ width: '100%', height: 300 }}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={drawable} margin={{ top: 8, right: 24, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="label" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} domain={['auto', 'auto']} />
              <Tooltip
                formatter={(value) => [String(value ?? '—'), 'مقدار QC']}
                labelFormatter={(label) => `زمان: ${label}`}
              />
              <Line
                type="monotone"
                dataKey="value"
                stroke="#1d4ed8"
                dot={{ r: 3 }}
                connectNulls={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {payload && payload.points.length > 0 ? (
        <Space size={4} wrap style={{ marginTop: 12 }}>
          {Array.from(new Set(payload.points.map((point) => point.status))).map((status) => (
            <Tag key={status} color={STATUS_COLORS[status] ?? 'default'}>
              {payload.points.find((point) => point.status === status)?.status_label ?? status}
            </Tag>
          ))}
          <Text type="secondary" style={{ fontSize: 12 }}>
            واحد و معیار هر نقطه در فهرست ارزیابی‌های QC است.
          </Text>
        </Space>
      ) : null}
    </Card>
  );
}
