import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Row,
  Space,
  Spin,
  Table,
  Tag,
  Typography,
} from 'antd';
import type { TableProps } from 'antd';
import { ArrowLeftOutlined, ReloadOutlined } from '@ant-design/icons';

import {
  fetchIdentifiers,
  fetchPreview,
  fetchStatusHistory,
  type IdentifierEntry,
  type IdentifiersPayload,
  type PreviewPayload,
  type StatusHistoryPayload,
} from '../../api/imports';
import RawDataBadge from '../../components/RawDataBadge';
import { formatCount, formatDateTime } from '../../utils/format';
import FileStatusTimeline from './FileStatusTimeline';
import ParseIssuesTable from './ParseIssuesTable';
import SheetStatusCards from './SheetStatusCards';
import ValueStateSummary from './ValueStateSummary';
import ValuesTable from './ValuesTable';

const { Text, Title } = Typography;

const PAGE_SIZE = 500;

const MAPPING_LABELS: Record<string, string> = {
  draft: 'پیش‌نویس (تأییدنشده)',
  approved: 'تأییدشده',
};

const remainingColumns: TableProps<IdentifierEntry>['columns'] = [
  {
    title: 'شناسهٔ خام',
    dataIndex: 'raw_text',
    width: 200,
    render: (text: string) => <Text dir="ltr">{text}</Text>,
  },
  {
    title: 'قرائت‌ها',
    dataIndex: 'reading_count',
    width: 110,
    render: (count: number) => <Text dir="ltr">{formatCount(count)}</Text>,
  },
  {
    title: 'شیت‌ها',
    dataIndex: 'sheets',
    render: (sheets: string[]) => <Text dir="ltr">{sheets.join('، ')}</Text>,
  },
  {
    title: 'وضعیت نگاشت',
    width: 200,
    render: (_, row) => {
      if (row.conflict_sample_codes.length > 0) {
        return <Tag color="red">تعارض با نمونهٔ {row.conflict_sample_codes.join('، ')}</Tag>;
      }
      if (!row.mapping) {
        return <Tag color="orange">بدون نگاشت</Tag>;
      }
      return (
        <Tag color={row.mapping.status === 'approved' ? 'green' : 'orange'}>
          {MAPPING_LABELS[row.mapping.status] ?? row.mapping.status}
          {row.mapping.sample_code ? ` → ${row.mapping.sample_code}` : ''}
        </Tag>
      );
    },
  },
];

/**
 * Read-only structural preview: sheets, counts, value states, issues, status chain and
 * remaining mappings. There is deliberately no approve/publish action in this page
 * (003 FR-004, SC-003).
 */
export default function ImportPreview() {
  const { id } = useParams<{ id: string }>();
  const fileId = Number(id);

  const [preview, setPreview] = useState<PreviewPayload | null>(null);
  const [history, setHistory] = useState<StatusHistoryPayload | null>(null);
  const [identifiers, setIdentifiers] = useState<IdentifiersPayload | null>(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(
    async (nextPage: number) => {
      if (!Number.isFinite(fileId) || fileId <= 0) {
        setError('شناسهٔ فایل معتبر نیست.');
        return;
      }
      setLoading(true);
      try {
        const [previewPayload, historyPayload, identifiersPayload] = await Promise.all([
          fetchPreview(fileId, nextPage, PAGE_SIZE),
          fetchStatusHistory(fileId),
          fetchIdentifiers(fileId),
        ]);
        setPreview(previewPayload);
        setHistory(historyPayload);
        setIdentifiers(identifiersPayload);
        setPage(previewPayload.pagination.page);
        setError(null);
      } catch (caught) {
        setError(caught instanceof Error ? caught.message : 'دریافت پیش‌نمایش انجام نشد.');
      } finally {
        setLoading(false);
      }
    },
    [fileId],
  );

  useEffect(() => {
    void load(1);
  }, [load]);

  if (error && !preview) {
    return (
      <Space orientation="vertical" size="large" style={{ width: '100%' }}>
        <Alert type="error" showIcon title={error} />
        <Link to="/imports">
          <Button icon={<ArrowLeftOutlined />}>بازگشت به فهرست فایل‌ها</Button>
        </Link>
      </Space>
    );
  }

  if (!preview) {
    return (
      <Space style={{ padding: 48 }}>
        <Spin />
        <Text>در حال دریافت پیش‌نمایش ساختاری…</Text>
      </Space>
    );
  }

  // The identifiers endpoint returns unmapped ids as text; the detailed rows come from
  // the per-identifier list, so a remainder row keeps its counts, sheets and conflict.
  const unmappedIds = new Set(identifiers?.unmapped ?? []);
  const remaining = (identifiers?.identifiers ?? []).filter((entry) =>
    unmappedIds.has(entry.raw_text),
  );
  const totalReadings = preview.pagination.total_readings;
  const firstRow = (page - 1) * preview.pagination.page_size + 1;
  const lastRow = (page - 1) * preview.pagination.page_size + preview.readings.length;

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <Space wrap style={{ justifyContent: 'space-between', width: '100%' }}>
        <Link to="/imports">
          <Button icon={<ArrowLeftOutlined />}>فهرست فایل‌ها</Button>
        </Link>
        <Space>
          <Button icon={<ReloadOutlined />} loading={loading} onClick={() => void load(page)}>
            تازه‌سازی
          </Button>
        </Space>
      </Space>

      <RawDataBadge />
      {error && <Alert type="error" showIcon title={error} closable onClose={() => setError(null)} />}

      <Card>
        <Title level={4} style={{ marginTop: 0 }}>
          <Text dir="ltr">{preview.original_filename}</Text>
        </Title>
        <Descriptions size="small" column={{ xs: 1, sm: 2, lg: 3 }} bordered>
          <Descriptions.Item label="وضعیت پردازش">
            <Tag>{history?.parse_status_label ?? preview.parse_status}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="نسخهٔ پارسر">
            <Text dir="ltr">{preview.parser_version}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="زمان بارگذاری">
            {formatDateTime(history?.uploaded_at)}
          </Descriptions.Item>
          <Descriptions.Item label="اثرانگشت SHA-256">
            <Text dir="ltr" copyable={{ text: preview.sha256 }} style={{ fontSize: 12 }}>
              {preview.sha256}
            </Text>
          </Descriptions.Item>
          <Descriptions.Item label="قرائت‌ها">
            <Text dir="ltr">{formatCount(preview.reading_count)}</Text>
          </Descriptions.Item>
          <Descriptions.Item label="مقادیر">
            <Text dir="ltr">{formatCount(preview.value_count)}</Text>
          </Descriptions.Item>
        </Descriptions>
      </Card>

      <Row gutter={[24, 24]}>
        <Col xs={24} xl={12}>
          <Card title="وضعیت و تاریخچهٔ پردازش">
            <FileStatusTimeline transitions={history?.transitions ?? []} />
          </Card>
        </Col>
        <Col xs={24} xl={12}>
          <Card title="موارد باقی‌مانده">
            {remaining.length === 0 ? (
              <Alert
                type="success"
                showIcon
                title="همهٔ شناسه‌های خام نگاشت و تأیید شده‌اند."
                description={
                  identifiers?.ready_for_qc
                    ? 'فایل از نظر نگاشت آمادهٔ مرحلهٔ بعد است؛ این صفحه فقط ساختار را نشان می‌دهد.'
                    : 'وضعیت نگاشت تأییدشده است، اما آمادگی فایل برای مرحلهٔ بعد تأیید نشده است.'
                }
              />
            ) : (
              <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
                <Alert
                  type="warning"
                  showIcon
                  title={`${formatCount(remaining.length)} شناسهٔ خام هنوز نگاشت تأییدشده ندارد.`}
                  description="تا تأیید نگاشت، فایل در وضعیت «نیازمند نگاشت» می‌ماند و ارزیابی QC روی آن آغاز نمی‌شود."
                />
                <Table<IdentifierEntry>
                  size="small"
                  bordered
                  rowKey="raw_text"
                  columns={remainingColumns}
                  dataSource={remaining}
                  scroll={{ x: 700 }}
                  pagination={false}
                />
              </Space>
            )}
          </Card>
        </Col>
      </Row>

      <Card title={`شیت‌های فایل (${formatCount(preview.sheets.length)})`}>
        <SheetStatusCards sheets={preview.sheets} />
      </Card>

      <Card title="توزیع وضعیت مقدارها">
        <ValueStateSummary
          counts={preview.value_state_counts}
          elementCounts={preview.element_counts}
          readingCount={preview.reading_count}
          valueCount={preview.value_count}
        />
      </Card>

      <Card title={`خطاهای ساختاری (${formatCount(preview.issues.length)})`}>
        <ParseIssuesTable issues={preview.issues} />
      </Card>

      <Card title="مقادیر خام">
        {preview.pagination.total_pages > 1 && (
          <>
            <Alert
              type="info"
              showIcon
              title="نمایش بخشی از ردیف‌ها"
              description={`این صفحه قرائت‌های ${formatCount(firstRow)} تا ${formatCount(lastRow)} از ${formatCount(totalReadings)} ردیف قرائت فایل را نشان می‌دهد؛ برای دیدن بقیه، صفحه را تغییر دهید.`}
              style={{ marginBottom: 12 }}
            />
            <Space style={{ marginBottom: 12 }}>
              <Button
                disabled={!preview.pagination.has_previous || loading}
                onClick={() => void load(Math.max(1, page - 1))}
              >
                صفحهٔ قبل
              </Button>
              <Text>
                صفحهٔ {formatCount(page)} از {formatCount(preview.pagination.total_pages)}
              </Text>
              <Button
                disabled={!preview.pagination.has_next || loading}
                onClick={() => void load(page + 1)}
              >
                صفحهٔ بعد
              </Button>
            </Space>
          </>
        )}
        <ValuesTable readings={preview.readings} loading={loading} />
      </Card>

      <Alert
        type="info"
        showIcon
        title="این نما فقط ساختار فایل را توصیف می‌کند."
        description="هیچ دکمهٔ تأیید یا انتشار نتیجه‌ای در این صفحه وجود ندارد؛ ارزیابی QC، تصحیح و گزارش در مراحل بعدی و پس از تأیید کارشناس فنی انجام می‌شود."
      />
    </Space>
  );
}
