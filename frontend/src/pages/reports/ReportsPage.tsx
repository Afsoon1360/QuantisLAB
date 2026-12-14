import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Input,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd';
import type { TableProps } from 'antd';
import { DownloadOutlined, PlusOutlined, ReloadOutlined } from '@ant-design/icons';

import {
  ApiError,
  fetchReports,
  fetchResultSets,
  issueReport,
  type ReportEntry,
  type ReportKind,
  type ResultSetEntry,
} from '../../api/reports';
import { useAuth } from '../../components/AuthContext';
import LatinText from '../../components/LatinText';
import { formatDateTime } from '../../utils/format';
import PdfExportButton from './PdfExportButton';

const { Text, Title } = Typography;

const KIND_COLORS: Record<string, string> = { customer: 'blue', internal: 'purple' };

const reportColumns = (canIssue: boolean): TableProps<ReportEntry>['columns'] => [
  {
    title: 'شماره گزارش',
    dataIndex: 'report_number',
    render: (value: string) => <LatinText>{value}</LatinText>,
  },
  {
    title: 'نسخه',
    dataIndex: 'revision',
    width: 90,
    render: (value: number) => <Text dir="ltr">{value}</Text>,
  },
  {
    title: 'نوع',
    dataIndex: 'kind',
    width: 130,
    render: (kind: string, row) => <Tag color={KIND_COLORS[kind] ?? 'default'}>{row.kind_label}</Tag>,
  },
  {
    title: 'وضعیت',
    dataIndex: 'status',
    width: 120,
    render: (status: string, row) => (
      <Tag color={status === 'published' ? 'green' : 'default'}>{row.status_label}</Tag>
    ),
  },
  {
    title: 'سازنده',
    dataIndex: 'issued_by',
    width: 140,
    render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'مجموعهٔ نتایج',
    dataIndex: 'result_set_label',
    render: (value: string) => value || '—',
  },
  {
    title: 'زمان صدور',
    dataIndex: 'created_at',
    width: 160,
    render: (value: string) => <Text>{formatDateTime(value)}</Text>,
  },
  {
    title: 'فایل',
    dataIndex: 'download_url',
    width: 110,
    render: (url: string) => (
      <Button size="small" icon={<DownloadOutlined />} href={url}>
        دانلود
      </Button>
    ),
  },
  {
    // 021: official Persian PDF of this exact version; a second button never appears
    // because the server returns the stored file for the same revision.
    title: 'PDF رسمی',
    key: 'pdf',
    width: 150,
    render: (_value: unknown, row) => (
      <PdfExportButton reportId={row.id} canCreate={canIssue} />
    ),
  },
];

/**
 * Report page (014 US3). The list, the immutable revisions and the download route all
 * belong to the server; the page only chooses a result set that already has an
 * approved version and asks the server to issue it.
 */
export default function ReportsPage() {
  const { user } = useAuth();
  const canIssue = (user?.capabilities ?? []).includes('results.approve');

  const [reports, setReports] = useState<ReportEntry[]>([]);
  const [resultSets, setResultSets] = useState<ResultSetEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [resultSetId, setResultSetId] = useState<number | undefined>(undefined);
  const [kind, setKind] = useState<ReportKind>('customer');
  const [reportNumber, setReportNumber] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [reportData, setData] = await Promise.all([fetchReports(), fetchResultSets()]);
      setReports(reportData.reports);
      setResultSets(setData.result_sets);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت فهرست گزارش‌ها انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const eligibleSets = useMemo(
    () => resultSets.filter((item) => item.approved_versions > 0),
    [resultSets],
  );

  const submit = async () => {
    if (!resultSetId) {
      setError('یک مجموعهٔ نتیجه با نسخهٔ تأییدشده انتخاب کنید.');
      return;
    }
    setBusy(true);
    try {
      const issued = await issueReport({
        result_set: resultSetId,
        kind,
        report_number: reportNumber.trim() || undefined,
      });
      message.success(`گزارش ${issued.report_number} نسخهٔ ${issued.revision} صادر شد.`);
      setOpen(false);
      setReportNumber('');
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'صدور گزارش انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div dir="rtl">
      <Space
        style={{ width: '100%', justifyContent: 'space-between', alignItems: 'flex-start' }}
        wrap
      >
        <div>
          <Title level={4} style={{ marginBottom: 0 }}>
            گزارش‌ها
          </Title>
          <Text type="secondary">
            هر نسخهٔ منتشرشده تغییرناپذیر است؛ نسخهٔ تازه فایل قبلی را بازنویسی نمی‌کند.
          </Text>
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={() => void load()} loading={loading}>
            تازه‌سازی
          </Button>
          {canIssue ? (
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>
              ساخت گزارش
            </Button>
          ) : null}
        </Space>
      </Space>

      {error ? (
        <Alert
          style={{ marginTop: 12 }}
          type="error"
          showIcon
          closable
          title={error}
          onClose={() => setError(null)}
        />
      ) : null}

      <Card style={{ marginTop: 16 }} styles={{ body: { padding: 0 } }}>
        <Table<ReportEntry>
          size="small"
          bordered
          rowKey="id"
          loading={loading}
          columns={reportColumns(canIssue)}
          dataSource={reports}
          scroll={{ x: 1100 }}
          locale={{ emptyText: 'هنوز گزارشی صادر نشده است.' }}
          pagination={reports.length > 20 ? { pageSize: 20 } : false}
        />
      </Card>

      <Modal
        open={open}
        title="ساخت گزارش"
        okText="صدور گزارش"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => void submit()}
        onCancel={() => setOpen(false)}
        destroyOnHidden
      >
        <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
          <Text type="secondary">
            فقط مجموعه‌هایی فهرست می‌شوند که دست‌کم یک نسخهٔ نتیجهٔ تأییدشده دارند.
          </Text>
          <Select
            style={{ width: '100%' }}
            placeholder="مجموعهٔ نتایج"
            value={resultSetId}
            onChange={setResultSetId}
            options={eligibleSets.map((item) => ({
              value: item.id,
              label: `${item.label || `مجموعهٔ ${item.id}`} — ${item.approved_versions} نسخهٔ تأییدشده`,
            }))}
            notFoundContent="مجموعهٔ تأییدشده‌ای نیست."
          />
          <Select
            style={{ width: '100%' }}
            value={kind}
            onChange={setKind}
            options={[
              { value: 'customer', label: 'مشتری (بدون دادهٔ شناسایی‌کننده)' },
              { value: 'internal', label: 'بررسی داخلی' },
            ]}
          />
          <Input
            placeholder="شمارهٔ گزارش (خالی = شمارهٔ خودکار)"
            value={reportNumber}
            onChange={(event) => setReportNumber(event.target.value)}
            dir="ltr"
          />
          {eligibleSets.length === 0 ? (
            <Alert
              type="warning"
              showIcon
              title="هیچ مجموعهٔ نتیجه‌ای نسخهٔ تأییدشده ندارد؛ ابتدا در صفحهٔ بازبینی نتایج را تأیید کنید."
            />
          ) : null}
        </Space>
      </Modal>
    </div>
  );
}
