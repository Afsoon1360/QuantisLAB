import { useCallback, useEffect, useMemo, useState } from 'react';
import { Alert, Button, Card, Input, Space, Table, Tag, Typography, message } from 'antd';
import type { TableProps } from 'antd';
import { BarcodeOutlined, PlusOutlined, SearchOutlined } from '@ant-design/icons';
import { Link } from 'react-router-dom';

import {
  ApiError,
  searchSamples,
  type SampleSearchHit,
  type SampleStatus,
} from '../../api/samples';
import LatinText from '../../components/LatinText';
import { formatDateTime } from '../../utils/format';
import CopyCodeButton from './CopyCodeButton';
import DeviceListPanel from './DeviceListPanel';
import LabelPreview from './LabelPreview';
import SampleForm from './SampleForm';

const { Text, Title } = Typography;

export const STATUS_COLORS: Record<SampleStatus, string> = {
  accepted: 'blue',
  queued: 'geekblue',
  resulted: 'purple',
  reviewed: 'cyan',
  reported: 'green',
  voided: 'default',
};

const columnsFor = (
  onLabel: (row: SampleSearchHit) => void,
): TableProps<SampleSearchHit>['columns'] => [
  {
    title: 'شمارهٔ پذیرش',
    dataIndex: 'reception_number',
    width: 150,
    render: (value: string, row) => (
      <Link to={`/samples/${row.id}`}>
        <LatinText>{value}</LatinText>
      </Link>
    ),
  },
  {
    title: 'وضعیت',
    dataIndex: 'status',
    width: 130,
    render: (status: SampleStatus, row) => (
      <Tag color={STATUS_COLORS[status] ?? 'default'}>{row.status_label}</Tag>
    ),
  },
  { title: 'پروژه', dataIndex: 'project_code', width: 130 },
  {
    title: 'پرونده',
    dataIndex: 'case_code',
    width: 140,
    render: (code: string | null, row) =>
      code && row.case ? <Link to={`/cases/${row.case}`}>{code}</Link> : '—',
  },
  {
    title: 'شناسهٔ مشتری',
    dataIndex: 'client_reference',
    render: (value: string) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'زمان پذیرش',
    dataIndex: 'accepted_at',
    width: 170,
    render: (value: string) => formatDateTime(value),
  },
  {
    title: 'نگاشت شناسهٔ خام',
    dataIndex: 'mapping_status',
    width: 170,
    render: (status: string, row) =>
      row.matched_raw_ids.length === 0 ? (
        '—'
      ) : (
        <Tag color={status === 'draft' ? 'orange' : 'green'}>{row.mapping_label}</Tag>
      ),
  },
  {
    title: 'کپی و برچسب',
    key: 'actions',
    width: 210,
    render: (_value, row) => (
      <Space size={4}>
        <CopyCodeButton code={row.reception_number} />
        <Button
          size="small"
          type="text"
          icon={<BarcodeOutlined />}
          onClick={() => onLabel(row)}
        >
          برچسب
        </Button>
      </Space>
    ),
  },
];

/**
 * Sample search and reception (017 US1/US3). An empty box lists nothing: a search is
 * explicit, and the server therefore never returns the whole sample book by accident.
 */
export default function SampleList() {
  const [query, setQuery] = useState('');
  const [rows, setRows] = useState<SampleSearchHit[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [labelSample, setLabelSample] = useState<SampleSearchHit | null>(null);
  const columns = useMemo(() => columnsFor(setLabelSample), []);

  const search = useCallback(async (text: string) => {
    if (!text.trim()) {
      setRows([]);
      return;
    }
    setLoading(true);
    try {
      const data = await searchSamples(text.trim());
      setRows(data.results);
      setError(null);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'جست‌وجو انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const handle = window.setTimeout(() => void search(query), 300);
    return () => window.clearTimeout(handle);
  }, [query, search]);

  return (
    <div dir="rtl">
      <Space style={{ width: '100%', justifyContent: 'space-between' }} wrap>
        <div>
          <Title level={4} style={{ marginBottom: 0 }}>
            نمونه‌ها و پرونده‌ها
          </Title>
          <Text type="secondary">
            جست‌وجو با شمارهٔ پذیرش، شناسهٔ مشتری، عنوان پروژه یا شناسهٔ خام دستگاه.
          </Text>
        </div>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setFormOpen(true)}>
          پذیرش نمونه
        </Button>
      </Space>

      <Card style={{ marginTop: 16 }} styles={{ body: { padding: 0 } }}>
        <div style={{ padding: 16 }}>
          <Input
            allowClear
            prefix={<SearchOutlined />}
            placeholder="شمارهٔ پذیرش یا شناسهٔ دستگاه"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            style={{ maxWidth: 420 }}
          />
        </div>
        {error ? <Alert type="error" showIcon title={error} style={{ margin: 16 }} /> : null}
        <Table<SampleSearchHit>
          size="small"
          bordered
          rowKey="id"
          loading={loading}
          columns={columns}
          dataSource={rows}
          scroll={{ x: 1000 }}
          locale={{ emptyText: 'برای دیدن نمونه‌ها، عبارت جست‌وجو را وارد کنید.' }}
          pagination={rows.length > 20 ? { pageSize: 20 } : false}
        />
      </Card>

      <DeviceListPanel />

      <LabelPreview
        open={labelSample !== null}
        sampleId={labelSample?.id ?? 0}
        code={labelSample?.reception_number ?? ''}
        onClose={() => setLabelSample(null)}
      />

      <SampleForm
        open={formOpen}
        onClose={() => setFormOpen(false)}
        onCreated={(sample) => {
          message.success(`نمونهٔ ${sample.reception_number} ثبت شد.`);
          setQuery(sample.reception_number);
        }}
      />
    </div>
  );
}
