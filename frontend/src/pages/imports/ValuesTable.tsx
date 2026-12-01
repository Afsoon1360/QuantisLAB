import { Table, Tag, Typography } from 'antd';
import type { TableProps } from 'antd';
import type { PreviewReading, PreviewValue, ValueState } from '../../api/imports';
import RawDataBadge from '../../components/RawDataBadge';
import { formatCount } from '../../utils/format';
import { STATE_COLORS, STATE_LABELS } from './ValueStateSummary';

const { Text } = Typography;

interface ValueRow {
  key: string;
  sheet: string;
  row_number: number;
  raw_sample_id: string;
  read_at_text: string;
  value: PreviewValue;
}

function flatten(readings: PreviewReading[]): ValueRow[] {
  return readings.flatMap((reading) =>
    reading.values.map((value) => ({
      key: `${reading.id}-${value.source_cell}-${value.element}`,
      sheet: reading.sheet,
      row_number: reading.row_number,
      raw_sample_id: reading.raw_sample_id,
      read_at_text: reading.read_at_text,
      value,
    })),
  );
}

const columns: TableProps<ValueRow>['columns'] = [
  { title: 'شیت', dataIndex: 'sheet', width: 180, fixed: 'right' },
  {
    title: 'ردیف فایل',
    dataIndex: 'row_number',
    width: 90,
    render: (row: number) => <Text dir="ltr">{formatCount(row)}</Text>,
  },
  {
    title: 'شناسهٔ خام',
    dataIndex: 'raw_sample_id',
    width: 130,
    render: (text: string) => <Text dir="ltr">{text || '—'}</Text>,
  },
  {
    title: 'زمان قرائت (خام)',
    dataIndex: 'read_at_text',
    width: 170,
    render: (text: string) => <Text dir="ltr">{text || '—'}</Text>,
  },
  {
    title: 'عنصر',
    width: 90,
    render: (_, row) => <Text dir="ltr">{row.value.element}</Text>,
  },
  {
    title: 'طول‌موج (nm)',
    width: 120,
    render: (_, row) => <Text dir="ltr">{row.value.wavelength_nm ?? '—'}</Text>,
  },
  {
    title: 'واحد',
    width: 90,
    render: (_, row) => <Text dir="ltr">{row.value.unit || '—'}</Text>,
  },
  {
    title: 'سرستون فعال',
    width: 190,
    render: (_, row) => <Text dir="ltr">{row.value.active_header}</Text>,
  },
  {
    title: 'متن خام',
    width: 110,
    render: (_, row) => <Text dir="ltr">{row.value.raw_text || '(خالی)'}</Text>,
  },
  {
    title: 'سلول',
    width: 90,
    render: (_, row) => <Text dir="ltr">{row.value.source_cell}</Text>,
  },
  {
    title: 'وضعیت مقدار',
    width: 130,
    render: (_, row) => (
      <Tag color={STATE_COLORS[row.value.value_state as ValueState] ?? 'default'}>
        {STATE_LABELS[row.value.value_state as ValueState] ?? row.value.value_state}
      </Tag>
    ),
  },
];

interface Props {
  readings: PreviewReading[];
  loading?: boolean;
}

/**
 * Raw values with two-axis scrolling, a sticky header and client-side paging, so a file
 * with thousands of cells stays navigable (003 US3, SC-004). The identifier and the sheet
 * column stay pinned while scrolling horizontally in RTL.
 */
export default function ValuesTable({ readings, loading = false }: Props) {
  const rows = flatten(readings);

  return (
    <>
      <RawDataBadge mode="tag" />
      <Table<ValueRow>
        size="small"
        bordered
        sticky
        rowKey="key"
        loading={loading}
        columns={columns}
        dataSource={rows}
        scroll={{ x: 1500, y: 520 }}
        style={{ marginTop: 8 }}
        locale={{ emptyText: 'در این صفحه مقدار قابل نمایشی نیست.' }}
        pagination={{
          defaultPageSize: 50,
          showSizeChanger: true,
          pageSizeOptions: ['50', '100', '200', '500'],
          showTotal: (total) => `${formatCount(total)} مقدار در این بخش`,
        }}
      />
    </>
  );
}
