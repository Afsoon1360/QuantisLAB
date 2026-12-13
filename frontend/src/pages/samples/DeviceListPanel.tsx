import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Checkbox,
  Input,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd';
import type { TableProps } from 'antd';
import { CheckOutlined, DownloadOutlined, PlusOutlined } from '@ant-design/icons';

import {
  ApiError,
  approveTemplate,
  createTemplate,
  deviceListUrl,
  fetchExports,
  fetchTemplates,
  type DeviceListExportEntry,
  type DeviceListFormat,
  type DeviceListTemplateEntry,
  type TemplateListPayload,
} from '../../api/deviceList';
import { useAuth } from '../../components/AuthContext';
import LatinText from '../../components/LatinText';
import { formatDateTime } from '../../utils/format';

const { Text, Title } = Typography;

const STATUS_OPTIONS = [
  { value: '', label: 'همهٔ وضعیت‌ها' },
  { value: 'accepted', label: 'پذیرش‌شده' },
  { value: 'queued', label: 'در صف آزمایش' },
  { value: 'resulted', label: 'نتیجه ثبت شد' },
  { value: 'reviewed', label: 'بازبینی‌شده' },
  { value: 'reported', label: 'گزارش‌شده' },
];

const exportColumns: TableProps<DeviceListExportEntry>['columns'] = [
  {
    title: 'فایل',
    dataIndex: 'file_name',
    render: (value: string) => <LatinText>{value}</LatinText>,
  },
  {
    title: 'قالب',
    dataIndex: 'template_version',
    width: 120,
    render: (value: number | null) =>
      value === null ? <Tag color="orange">قالب عمومی</Tag> : <Text>v{value}</Text>,
  },
  { title: 'شمار ردیف', dataIndex: 'row_count', width: 100 },
  { title: 'باطل حذف‌شده', dataIndex: 'excluded_voided', width: 120 },
  {
    title: 'سازنده',
    dataIndex: 'created_by',
    width: 130,
    render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'زمان',
    dataIndex: 'created_at',
    width: 170,
    render: (value: string) => formatDateTime(value),
  },
];

/**
 * Instrument list (018 US1/US3). The warning comes from the server; the column set is
 * an approved template version, and only the scientific role may approve a new one.
 */
export default function DeviceListPanel() {
  const { user } = useAuth();
  const canManage =
    (user?.capabilities ?? []).includes('results.approve') ||
    (user?.capabilities ?? []).includes('rules.approve');

  const [month, setMonth] = useState('');
  const [status, setStatus] = useState('');
  const [format, setFormat] = useState<DeviceListFormat>('csv');
  const [includeVoided, setIncludeVoided] = useState(false);
  const [data, setData] = useState<TemplateListPayload | null>(null);
  const [exports, setExports] = useState<DeviceListExportEntry[]>([]);
  const [draftColumns, setDraftColumns] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const [templateData, exportData] = await Promise.all([
        fetchTemplates(),
        fetchExports(),
      ]);
      setData(templateData);
      setExports(exportData.exports);
      setError(null);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'دریافت قالب فهرست انجام نشد.');
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const fieldOptions = useMemo(
    () =>
      Object.entries(data?.allowed_fields ?? {}).map(([value, label]) => ({
        value,
        label: `${label} (${value})`,
      })),
    [data],
  );

  const href = deviceListUrl({
    file_format: format,
    month: month.trim(),
    status,
    include_voided: includeVoided,
  });

  const createDraft = async () => {
    if (draftColumns.length === 0) {
      setError('دست‌کم یک ستون انتخاب کنید.');
      return;
    }
    setBusy(true);
    try {
      await createTemplate(draftColumns);
      message.success('نسخهٔ پیش‌نویس قالب ساخته شد.');
      setDraftColumns([]);
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'ساخت نسخهٔ قالب انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const approve = async (id: number) => {
    setBusy(true);
    try {
      await approveTemplate(id);
      message.success('نسخهٔ قالب تأیید شد؛ نسخهٔ قبلی منسوخ می‌شود.');
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'تأیید قالب انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card
      style={{ marginTop: 16 }}
      title="فهرست شناسه‌ها برای دستگاه"
      extra={
        <Button
          type="primary"
          icon={<DownloadOutlined />}
          href={href}
          target="_blank"
          rel="noopener"
        >
          دریافت {format === 'csv' ? 'CSV' : 'XLSX'}
        </Button>
      }
    >
      <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
        {data ? (
          <Alert
            type={data.active_template ? 'info' : 'warning'}
            showIcon
            title={
              data.active_template
                ? 'قالب تأییدشدهٔ مسئول فنی استفاده می‌شود.'
                : 'قالب عمومی است و روی دستگاه آزموده نشده؛ فایل همین هشدار را دارد.'
            }
            description={<Text type="secondary">{data.warning}</Text>}
          />
        ) : null}

        <Space wrap>
          <Input
            placeholder="ماه شمسی: 1405-09"
            value={month}
            onChange={(event) => setMonth(event.target.value)}
            style={{ width: 170 }}
            dir="ltr"
          />
          <Select
            style={{ width: 190 }}
            value={status}
            onChange={setStatus}
            options={STATUS_OPTIONS}
          />
          <Select
            style={{ width: 140 }}
            value={format}
            onChange={setFormat}
            options={[
              { value: 'csv', label: 'CSV' },
              { value: 'xlsx', label: 'XLSX' },
            ]}
          />
          <Checkbox
            checked={includeVoided}
            onChange={(event) => setIncludeVoided(event.target.checked)}
          >
            نمونه‌های باطل هم بیایند
          </Checkbox>
        </Space>

        <Text type="secondary">
          نمونهٔ باطل به‌صورت پیش‌فرض از فهرست حذف می‌شود و شمار آن در سابقهٔ خروجی ثبت
          می‌گردد.
        </Text>

        {error ? (
          <Alert type="error" showIcon closable title={error} onClose={() => setError(null)} />
        ) : null}

        {canManage && data ? (
          <Card size="small" title="نسخهٔ قالب">
            <Space orientation="vertical" size="small" style={{ width: '100%' }}>
              {data.templates.length === 0 ? (
                <Text type="secondary">
                  هنوز نسخه‌ای ساخته نشده است؛ ستون‌های عمومی:{' '}
                  {data.general_labels.join('، ')}
                </Text>
              ) : (
                <Space wrap>
                  {data.templates.map((row: DeviceListTemplateEntry) => (
                    <Tag
                      key={row.id}
                      color={
                        row.status === 'approved'
                          ? 'green'
                          : row.status === 'retired'
                            ? 'default'
                            : 'blue'
                      }
                    >
                      v{row.version_number} — {row.status_label}
                    </Tag>
                  ))}
                </Space>
              )}
              <Select
                mode="multiple"
                style={{ width: '100%' }}
                placeholder="ستون‌های نسخهٔ تازه"
                value={draftColumns}
                onChange={setDraftColumns}
                options={fieldOptions}
              />
              <Space>
                <Button
                  icon={<PlusOutlined />}
                  loading={busy}
                  onClick={() => void createDraft()}
                >
                  ساخت پیش‌نویس
                </Button>
                {data.templates
                  .filter((row) => row.status === 'draft')
                  .map((row) => (
                    <Button
                      key={row.id}
                      type="primary"
                      icon={<CheckOutlined />}
                      loading={busy}
                      onClick={() => void approve(row.id)}
                    >
                      تأیید v{row.version_number}
                    </Button>
                  ))}
              </Space>
            </Space>
          </Card>
        ) : null}

        <Title level={5} style={{ marginBottom: 0 }}>
          خروجی‌های صادرشده
        </Title>
        <Table<DeviceListExportEntry>
          size="small"
          bordered
          rowKey="id"
          columns={exportColumns}
          dataSource={exports}
          pagination={false}
          scroll={{ x: 800 }}
          locale={{ emptyText: 'هنوز فهرستی صادر نشده است.' }}
        />
      </Space>
    </Card>
  );
}
