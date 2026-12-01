import { Empty, Table, Tag, Typography } from 'antd';
import type { TableProps } from 'antd';
import type { PreviewIssue } from '../../api/imports';
import RawDataBadge from '../../components/RawDataBadge';
import { formatCount } from '../../utils/format';

const { Text } = Typography;

const SEVERITY_LABELS: Record<PreviewIssue['severity'], string> = {
  info: 'اطلاع',
  warning: 'هشدار',
  error: 'خطا',
};

const SEVERITY_COLORS: Record<PreviewIssue['severity'], string> = {
  info: 'blue',
  warning: 'orange',
  error: 'red',
};

const columns: TableProps<PreviewIssue>['columns'] = [
  {
    title: 'شدت',
    dataIndex: 'severity',
    width: 90,
    render: (severity: PreviewIssue['severity']) => (
      <Tag color={SEVERITY_COLORS[severity]}>{SEVERITY_LABELS[severity] ?? severity}</Tag>
    ),
  },
  {
    title: 'شیت',
    dataIndex: 'sheet',
    width: 180,
    render: (sheet: string) => <Text dir="ltr">{sheet || '—'}</Text>,
  },
  {
    title: 'سلول',
    dataIndex: 'cell',
    width: 90,
    render: (cell: string) => <Text dir="ltr">{cell || '—'}</Text>,
  },
  {
    title: 'کد ساختاری',
    dataIndex: 'code',
    width: 170,
    render: (code: string) => <Text dir="ltr" type="secondary">{code}</Text>,
  },
  { title: 'پیام', dataIndex: 'message' },
];

interface Props {
  issues: PreviewIssue[];
}

/**
 * Structural issues with their sheet and cell (003 FR-007). The table reports the
 * problem; it never turns the cell into a value or a verdict.
 */
export default function ParseIssuesTable({ issues }: Props) {
  return (
    <>
      <RawDataBadge mode="tag" />
      {issues.length === 0 ? (
        <Empty description="نکتهٔ ساختاری ثبت‌شده‌ای برای این فایل نیست." />
      ) : (
        <Table<PreviewIssue>
          size="small"
          bordered
          rowKey={(row) => `${row.code}-${row.sheet}-${row.cell}`}
          columns={columns}
          dataSource={issues}
          scroll={{ x: 900 }}
          pagination={
            issues.length > 50
              ? { pageSize: 50, showTotal: (total) => `${formatCount(total)} نکتهٔ ساختاری` }
              : false
          }
          style={{ marginTop: 8 }}
        />
      )}
    </>
  );
}
