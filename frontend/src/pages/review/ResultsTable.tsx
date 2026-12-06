import { Button, Space, Table, Tag, Tooltip, Typography } from 'antd';
import type { TableProps } from 'antd';
import { CheckOutlined, EditOutlined, FileSearchOutlined } from '@ant-design/icons';

import LatinText from '../../components/LatinText';
import type { RunResultRow } from '../../api/results';

const { Text } = Typography;

const STATUS_COLORS: Record<string, string> = {
  ok: 'green',
  needs_review: 'orange',
  retest_or_dilution_required: 'red',
  undefined: 'default',
};

const QC_COLORS: Record<string, string> = {
  accepted: 'green',
  rejected: 'red',
  unknown: 'default',
  undefined_rule: 'default',
  needs_review: 'orange',
};

export function isSelectable(row: RunResultRow): boolean {
  return !row.needs_review && row.pending_approval;
}

/**
 * Result table of one run (013 US1).
 *
 * Columns follow spec §8.1; each element keeps its own verdict, and the raw text is
 * shown exactly as read from the file. No row is a single run-wide judgement.
 */
export default function ResultsTable({
  rows,
  loading,
  canReview,
  selectedIds,
  onSelect,
  onTrace,
  onChange,
  onApprove,
}: {
  rows: RunResultRow[];
  loading: boolean;
  canReview: boolean;
  selectedIds: number[];
  onSelect: (ids: number[]) => void;
  onTrace: (row: RunResultRow) => void;
  onChange: (row: RunResultRow) => void;
  onApprove: (row: RunResultRow) => void;
}) {
  const columns: TableProps<RunResultRow>['columns'] = [
    {
      title: 'شناسه نمونه',
      dataIndex: 'sample_id',
      key: 'sample_id',
      fixed: 'right',
      width: 140,
      render: (value: string) => <LatinText>{value || '—'}</LatinText>,
    },
    {
      title: 'عنصر',
      dataIndex: 'element',
      key: 'element',
      width: 80,
      render: (value: string) => <LatinText>{value}</LatinText>,
    },
    {
      title: 'طول‌موج (nm)',
      dataIndex: 'wavelength',
      key: 'wavelength',
      width: 110,
      render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
    },
    {
      title: 'مقدار خام',
      key: 'raw',
      width: 130,
      render: (_, row) => (
        <Space size={4}>
          <LatinText>{row.raw_text || '—'}</LatinText>
          {row.value_state !== 'numeric' ? <Tag color="orange">{row.value_state}</Tag> : null}
        </Space>
      ),
    },
    {
      title: 'وضعیت QC',
      key: 'qc',
      width: 150,
      render: (_, row) => (
        <Tag color={QC_COLORS[row.qc.status ?? ''] ?? 'default'}>{row.qc.label}</Tag>
      ),
    },
    {
      title: 'تبدیل‌ها',
      key: 'conversions',
      width: 190,
      render: (_, row) =>
        row.conversions.length === 0 ? (
          <Text type="secondary">—</Text>
        ) : (
          <Space direction="vertical" size={2}>
            {row.conversions.map((item, index) => (
              <Text key={`${item.conversion}-${index}`} type="secondary">
                {item.conversion_label}: {item.status_label}
              </Text>
            ))}
          </Space>
        ),
    },
    {
      title: 'پیشنهادی',
      key: 'proposed',
      width: 130,
      render: (_, row) =>
        row.proposed_value ? (
          <Space size={4}>
            <LatinText>{row.proposed_value}</LatinText>
            <Tooltip title="مقدار پیشنهادی است و تا تأیید، مقدار رسمی نیست.">
              <Tag color="blue">پیشنهاد</Tag>
            </Tooltip>
          </Space>
        ) : row.execution_mode === 'off' ? (
          <Text type="secondary">حالت خاموش</Text>
        ) : (
          <Text type="secondary">—</Text>
        ),
    },
    {
      title: 'مقدار رسمی',
      key: 'official',
      width: 130,
      render: (_, row) =>
        row.official_value ? <LatinText>{row.official_value}</LatinText> : <Text type="secondary">—</Text>,
    },
    { title: 'واحد', dataIndex: 'unit', key: 'unit', width: 90 },
    {
      title: 'وضعیت نتیجه',
      key: 'status',
      width: 190,
      render: (_, row) => (
        <Space direction="vertical" size={2}>
          <Tag color={STATUS_COLORS[row.status] ?? 'default'}>{row.status_label}</Tag>
          {row.note ? (
            <Text type="secondary" style={{ fontSize: 12 }}>
              {row.note}
            </Text>
          ) : null}
          {row.retest.required ? (
            <Tooltip title="درخواست و چرخهٔ رقیق‌سازی در پلن ۰۱۶ پیاده‌سازی می‌شود؛ در این نسخه فقط نشانه‌گذاری شده است.">
              <Button size="small" disabled>
                چرخهٔ رقیق‌سازی
              </Button>
            </Tooltip>
          ) : null}
        </Space>
      ),
    },
    {
      title: 'تأیید',
      key: 'review',
      width: 130,
      render: (_, row) => (
        <Tag color={row.review.status === 'approved' ? 'green' : 'orange'}>
          {row.review.version_no ? `v${row.review.version_no} — ` : ''}
          {row.review.status_label}
        </Tag>
      ),
    },
    {
      title: 'عملیات',
      key: 'actions',
      width: 190,
      render: (_, row) => (
        <Space size={4}>
          <Button size="small" icon={<FileSearchOutlined />} onClick={() => onTrace(row)}>
            جزئیات
          </Button>
          {canReview ? (
            <Button size="small" icon={<EditOutlined />} onClick={() => onChange(row)}>
              تغییر
            </Button>
          ) : null}
          {canReview && row.pending_approval && !row.needs_review ? (
            <Button size="small" type="primary" icon={<CheckOutlined />} onClick={() => onApprove(row)}>
              تأیید
            </Button>
          ) : null}
        </Space>
      ),
    },
  ];

  return (
    <Table
      size="small"
      rowKey="id"
      columns={columns}
      dataSource={rows}
      loading={loading}
      scroll={{ x: 'max-content' }}
      pagination={false}
      rowSelection={{
        selectedRowKeys: selectedIds,
        onChange: (keys) => onSelect(keys.map(Number)),
        getCheckboxProps: (row) => ({ disabled: !isSelectable(row) }),
      }}
    />
  );
}
