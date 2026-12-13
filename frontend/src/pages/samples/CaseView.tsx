import { useEffect, useState } from 'react';
import { Alert, Button, Card, Space, Statistic, Table, Tag, Typography } from 'antd';
import type { TableProps } from 'antd';
import { ArrowLeftOutlined } from '@ant-design/icons';
import { Link, useParams } from 'react-router-dom';

import {
  ApiError,
  fetchCase,
  type CasePayload,
  type SampleEntry,
  type SampleStatus,
} from '../../api/samples';
import LatinText from '../../components/LatinText';
import { formatDateTime } from '../../utils/format';
import { STATUS_COLORS } from './SampleList';

const { Text, Title } = Typography;

const columns: TableProps<SampleEntry>['columns'] = [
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
  {
    title: 'شناسهٔ مشتری',
    dataIndex: 'client_reference',
    render: (value: string) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'منشأ',
    dataIndex: 'origin',
    width: 110,
    render: (value: string) => (value === 'internal' ? 'داخلی' : 'خارجی'),
  },
  {
    title: 'زمان پذیرش',
    dataIndex: 'accepted_at',
    width: 170,
    render: (value: string) => formatDateTime(value),
  },
];

/**
 * Case file (017 US3): all samples of one case with a status count from the server.
 * Nothing is counted in the browser.
 */
export default function CaseView() {
  const params = useParams();
  const caseId = Number(params.id);
  const [data, setData] = useState<CasePayload | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!Number.isFinite(caseId)) {
      return;
    }
    void fetchCase(caseId)
      .then((payload) => {
        setData(payload);
        setError(null);
      })
      .catch((caught) =>
        setError(caught instanceof ApiError ? caught.message : 'دریافت پرونده انجام نشد.'),
      );
  }, [caseId]);

  if (!data) {
    return (
      <div dir="rtl">
        {error ? <Alert type="error" showIcon title={error} /> : <Text>در حال دریافت…</Text>}
        <div style={{ marginTop: 12 }}>
          <Link to="/samples">
            <ArrowLeftOutlined /> بازگشت به نمونه‌ها
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div dir="rtl">
      <Space style={{ width: '100%', justifyContent: 'space-between' }} wrap>
        <div>
          <Title level={4} style={{ marginBottom: 0 }}>
            پروندهٔ <LatinText>{data.case.code}</LatinText>
          </Title>
          <Text type="secondary">
            {data.case.title || 'بدون عنوان'} — {data.case.project_code} / {data.case.project_name}
          </Text>
        </div>
        <Link to="/samples">
          <Button icon={<ArrowLeftOutlined />}>بازگشت</Button>
        </Link>
      </Space>

      {error ? (
        <Alert type="error" showIcon title={error} style={{ marginTop: 12 }} />
      ) : null}

      <Card style={{ marginTop: 16 }}>
        <Space size="large" wrap>
          {Object.entries(data.status_labels).map(([value, label]) => (
            <Statistic
              key={value}
              title={label}
              value={data.status_counts[value] ?? 0}
              valueStyle={{ fontSize: 20 }}
            />
          ))}
        </Space>
      </Card>

      <Card style={{ marginTop: 16 }} title="نمونه‌های پرونده" styles={{ body: { padding: 0 } }}>
        <Table<SampleEntry>
          size="small"
          bordered
          rowKey="id"
          columns={columns}
          dataSource={data.samples}
          pagination={false}
          scroll={{ x: 800 }}
          locale={{ emptyText: 'این پرونده نمونه‌ای ندارد.' }}
        />
      </Card>
    </div>
  );
}
