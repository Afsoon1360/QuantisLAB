import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Alert,
  Button,
  Card,
  Input,
  Select,
  Space,
  Table,
  Tag,
  Typography,
} from 'antd';
import type { TableProps } from 'antd';
import { ReloadOutlined } from '@ant-design/icons';

import {
  fetchQcEvaluations,
  fetchQcTrend,
  type QcEvaluationRow,
} from '../../api/dashboard';
import LatinText from '../../components/LatinText';
import { formatDateTime } from '../../utils/format';

const { Text, Title } = Typography;

const STATUS_OPTIONS = [
  { value: '', label: 'همهٔ وضعیت‌ها' },
  { value: 'accepted', label: 'قبول' },
  { value: 'rejected', label: 'رد' },
  { value: 'needs_review', label: 'نیازمند بررسی' },
  { value: 'unknown', label: 'نامشخص' },
  { value: 'undefined_rule', label: 'قانون تعریف‌نشده' },
];

const STATUS_COLORS: Record<string, string> = {
  accepted: 'green',
  rejected: 'red',
  needs_review: 'orange',
};

const columns: TableProps<QcEvaluationRow>['columns'] = [
  {
    title: 'عنصر',
    dataIndex: 'element',
    width: 90,
    render: (value: string) => <LatinText>{value}</LatinText>,
  },
  {
    title: 'نوع QC',
    dataIndex: 'qc_kind_label',
    width: 160,
  },
  {
    title: 'مقدار مشاهده‌شده',
    dataIndex: 'observed',
    width: 140,
    render: (value: string | null) => <Text dir="ltr">{value ?? '—'}</Text>,
  },
  {
    title: 'مرجع',
    dataIndex: 'reference',
    width: 120,
    render: (value: string | null) => <Text dir="ltr">{value ?? '—'}</Text>,
  },
  {
    title: 'مقدار QC',
    dataIndex: 'value',
    width: 120,
    render: (value: string | null, row) => (
      <Text dir="ltr">
        {value ?? '—'} {value !== null ? row.unit : ''}
      </Text>
    ),
  },
  {
    title: 'وضعیت',
    dataIndex: 'status',
    width: 130,
    render: (status: string, row) => (
      <Tag color={STATUS_COLORS[status] ?? 'default'}>{row.status_label}</Tag>
    ),
  },
  {
    title: 'فایل',
    dataIndex: 'file_name',
    render: (value: string) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'زمان ثبت',
    dataIndex: 'created_at',
    width: 160,
    render: (value: string) => <Text>{formatDateTime(value)}</Text>,
  },
];

/**
 * QC evaluation list (014 FR-002). It is the destination of the two QC cards, so its
 * count is the same server count the dashboard shows.
 */
export default function QcEvaluationsPage() {
  const [params] = useSearchParams();
  const [status, setStatus] = useState(params.get('status') ?? '');
  const [element, setElement] = useState('');
  const [rows, setRows] = useState<QcEvaluationRow[]>([]);
  const [total, setTotal] = useState(0);
  const [elements, setElements] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [list, trend] = await Promise.all([
        fetchQcEvaluations({ status: status || undefined, element: element.trim() || undefined }),
        fetchQcTrend(),
      ]);
      setRows(list.evaluations);
      setTotal(list.count);
      setElements(trend.elements);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت ارزیابی‌های QC انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, [element, status]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div dir="rtl">
      <Title level={4} style={{ marginBottom: 0 }}>
        ارزیابی‌های QC
      </Title>
      <Text type="secondary">
        فقط حکم‌های ثبت‌شده توسط موتور نمایش داده می‌شود؛ این صفحه هیچ ارزیابی تازه‌ای نمی‌سازد.
      </Text>

      <Card style={{ marginTop: 16 }}>
        <Space wrap size="middle">
          <Select
            style={{ width: 200 }}
            value={status}
            options={STATUS_OPTIONS}
            onChange={(value) => setStatus(value)}
          />
          <Select
            allowClear
            style={{ width: 200 }}
            placeholder="همهٔ عناصر"
            value={element || undefined}
            options={elements.map((value) => ({ value, label: value }))}
            onChange={(value) => setElement(value ?? '')}
          />
          <Input
            allowClear
            style={{ width: 200 }}
            placeholder="جست‌وجوی عنصر"
            value={element}
            onChange={(event) => setElement(event.target.value)}
          />
          <Button icon={<ReloadOutlined />} onClick={() => void load()} loading={loading}>
            تازه‌سازی
          </Button>
          <Text type="secondary">مجموع: {total}</Text>
        </Space>
      </Card>

      {error ? <Alert style={{ marginTop: 12 }} type="error" showIcon title={error} /> : null}

      <Card style={{ marginTop: 16 }} styles={{ body: { padding: 0 } }}>
        <Table<QcEvaluationRow>
          size="small"
          bordered
          rowKey="id"
          loading={loading}
          columns={columns}
          dataSource={rows}
          scroll={{ x: 1000 }}
          locale={{ emptyText: 'ارزیابی QC مطابق این فیلتر ثبت نشده است.' }}
          pagination={rows.length > 20 ? { pageSize: 20 } : false}
        />
      </Card>
    </div>
  );
}
