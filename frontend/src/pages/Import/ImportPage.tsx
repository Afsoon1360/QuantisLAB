import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Space,
  Spin,
  Table,
  Tag,
  Typography,
  Upload,
} from 'antd';
import type { TableProps, UploadProps } from 'antd';
import { InboxOutlined } from '@ant-design/icons';

import {
  ApiError,
  fetchPreview,
  uploadFile,
  type PreviewPayload,
  type PreviewValue,
  type UploadResult,
  type ValueState,
} from '../../services/imports';

const { Dragger } = Upload;
const { Text, Title } = Typography;

const STATE_LABELS: Record<ValueState, string> = {
  numeric: 'عددی',
  zero: 'صفر',
  negative: 'منفی',
  text: 'متن',
  empty: 'خالی',
  less_than: 'کمتر از حد',
  greater_than: 'بیشتر از حد',
  parse_error: 'خطای خواندن',
};

const STATE_COLORS: Record<ValueState, string> = {
  numeric: 'default',
  zero: 'default',
  negative: 'orange',
  text: 'blue',
  empty: 'default',
  less_than: 'purple',
  greater_than: 'purple',
  parse_error: 'red',
};

const SHEET_STATUS_LABELS: Record<string, string> = {
  populated: 'دارای داده',
  empty: 'خالی',
  missing: 'غایب',
};

interface ValueRow {
  key: string;
  sheet: string;
  row_number: number;
  raw_sample_id: string;
  read_at_text: string;
  value: PreviewValue;
}

function flatten(payload: PreviewPayload): ValueRow[] {
  return payload.readings.flatMap((reading) =>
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

export default function ImportPage() {
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<UploadResult | null>(null);
  const [preview, setPreview] = useState<PreviewPayload | null>(null);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(100);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [duplicate, setDuplicate] = useState<{ file: File; existingId: number } | null>(null);

  const loadPreview = useCallback(async (id: number, nextPage: number, nextPageSize: number) => {
    setLoadingPreview(true);
    try {
      setPreview(await fetchPreview(id, nextPage, nextPageSize));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت پیش‌نمایش انجام نشد.');
    } finally {
      setLoadingPreview(false);
    }
  }, []);

  useEffect(() => {
    if (uploadResult) {
      void loadPreview(uploadResult.id, page, pageSize);
    }
    // The preview reloads only when the page or page size changes, not on every render.
  }, [uploadResult, page, pageSize, loadPreview]);

  const send = useCallback(
    async (file: File, confirmDuplicate = false) => {
      setUploading(true);
      setError(null);
      setDuplicate(null);
      try {
        const result = await uploadFile(file, confirmDuplicate);
        setUploadResult(result);
        setPreview(null);
        setPage(1);
        setPageSize(100);
      } catch (caught) {
        if (caught instanceof ApiError && caught.code === 'duplicate_file') {
          const existingId =
            typeof caught.payload.existing_id === 'number' ? caught.payload.existing_id : 0;
          setDuplicate({ file, existingId });
          setError(caught.message);
        } else {
          setError(caught instanceof Error ? caught.message : 'بارگذاری انجام نشد.');
        }
      } finally {
        setUploading(false);
      }
    },
    [],
  );

  const draggerProps: UploadProps = {
    name: 'file',
    accept: '.xlsx',
    multiple: false,
    showUploadList: false,
    disabled: uploading,
    customRequest: ({ file, onError }) => {
      void send(file as File).catch(onError);
    },
  };

  const rows = useMemo(() => (preview ? flatten(preview) : []), [preview]);

  const columns: TableProps<ValueRow>['columns'] = [
    { title: 'شیت', dataIndex: 'sheet', width: 180, fixed: 'right' },
    { title: 'ردیف', dataIndex: 'row_number', width: 80 },
    { title: 'شناسهٔ خام', dataIndex: 'raw_sample_id', width: 120, render: (text: string) => <Text dir="ltr">{text || '—'}</Text> },
    { title: 'زمان قرائت (خام)', dataIndex: 'read_at_text', width: 160, render: (text: string) => <Text dir="ltr">{text || '—'}</Text> },
    { title: 'عنصر', width: 90, render: (_, row) => <Text dir="ltr">{row.value.element}</Text> },
    { title: 'طول‌موج (nm)', width: 120, render: (_, row) => <Text dir="ltr">{row.value.wavelength_nm ?? '—'}</Text> },
    { title: 'واحد', width: 90, render: (_, row) => <Text dir="ltr">{row.value.unit || '—'}</Text> },
    { title: 'سرستون فعال', width: 180, render: (_, row) => <Text dir="ltr">{row.value.active_header}</Text> },
    { title: 'متن خام', width: 110, render: (_, row) => <Text dir="ltr">{row.value.raw_text || '(خالی)'}</Text> },
    { title: 'سلول', width: 80, render: (_, row) => <Text dir="ltr">{row.value.source_cell}</Text> },
    {
      title: 'وضعیت مقدار',
      width: 130,
      render: (_, row) => (
        <Tag color={STATE_COLORS[row.value.value_state]}>{STATE_LABELS[row.value.value_state]}</Tag>
      ),
    },
  ];

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Card title="بارگذاری فایل خروجی دستگاه ICP-OES">
        <Dragger {...draggerProps}>
          <p className="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p className="ant-upload-text">فایل اکسل دستگاه را انتخاب یا اینجا رها کنید</p>
          <p className="ant-upload-hint">
            فقط فایل <Text dir="ltr">.xlsx</Text> پذیرفته می‌شود؛ نوع واقعی محتوا جدا از پسوند بررسی
            می‌شود. مقدار خام، بدون اعتبار علمی.
          </p>
        </Dragger>

        {uploading && (
          <Space style={{ marginTop: 16 }}>
            <Spin size="small" />
            <Text>در حال بارگذاری و پارس ساختاری…</Text>
          </Space>
        )}

        {error && (
          <Alert
            style={{ marginTop: 16 }}
            type="error"
            showIcon
            closable
            message={error}
            onClose={() => setError(null)}
          />
        )}

        {duplicate && (
          <Alert
            style={{ marginTop: 16 }}
            type="warning"
            showIcon
            message="این فایل با همان اثرانگشت SHA-256 قبلاً ثبت شده است."
            description={
              <Space direction="vertical">
                <Text>
                  برای جلوگیری از نتیجهٔ تکراری هیچ رکورد تازه‌ای ساخته نشد. اگر ثبت نسخهٔ تکراری
                  لازم است، صریحاً تأیید کنید.
                </Text>
                <Button danger size="small" onClick={() => void send(duplicate.file, true)}>
                  ثبت به‌عنوان نسخهٔ تکراری
                </Button>
              </Space>
            }
          />
        )}
      </Card>

      {uploadResult && (
        <Card title="خلاصهٔ ساختاری فایل">
          <Descriptions size="small" column={{ xs: 1, sm: 2, lg: 3 }} bordered>
            <Descriptions.Item label="نام فایل">{uploadResult.original_filename}</Descriptions.Item>
            <Descriptions.Item label="وضعیت">{uploadResult.parse_status}</Descriptions.Item>
            <Descriptions.Item label="نسخهٔ پارسر">{uploadResult.parser_version}</Descriptions.Item>
            <Descriptions.Item label="اثرانگشت">
              <Text dir="ltr" copyable={{ text: uploadResult.sha256 }}>
                {uploadResult.sha256.slice(0, 20)}…
              </Text>
            </Descriptions.Item>
            <Descriptions.Item label="قرائت‌ها">{uploadResult.reading_count}</Descriptions.Item>
            <Descriptions.Item label="مقادیر">{uploadResult.value_count}</Descriptions.Item>
          </Descriptions>

          <div style={{ marginTop: 16 }}>
            <Title level={5}>شیت‌ها</Title>
            <Space wrap>
              {uploadResult.sheets.map((sheet) => (
                <Tag
                  key={sheet.name}
                  color={
                    sheet.status === 'populated'
                      ? 'green'
                      : sheet.status === 'missing'
                        ? 'red'
                        : 'default'
                  }
                >
                  <Text dir="ltr">{sheet.name}</Text> — {SHEET_STATUS_LABELS[sheet.status] ?? sheet.status}
                </Tag>
              ))}
            </Space>
          </div>
        </Card>
      )}

      {preview && (
        <Card title="پیش‌نمایش ساختاری (مقدار خام)">
          <Alert type="warning" showIcon message={preview.notice} style={{ marginBottom: 16 }} />

          <Space wrap size="large" style={{ marginBottom: 16 }}>
            <Text>قرائت‌ها: <strong>{preview.reading_count}</strong></Text>
            <Text>مقادیر: <strong>{preview.value_count}</strong></Text>
            {Object.entries(preview.value_state_counts).map(([state, count]) => (
              <Tag key={state} color={STATE_COLORS[state as ValueState] ?? 'default'}>
                {STATE_LABELS[state as ValueState] ?? state}: {count}
              </Tag>
            ))}
          </Space>

          {preview.issues.length > 0 && (
            <Alert
              type="info"
              showIcon
              style={{ marginBottom: 16 }}
              message={`${preview.issues.length} نکتهٔ ساختاری`}
              description={
                <ul style={{ margin: 0, paddingInlineStart: 20 }}>
                  {preview.issues.map((issue) => (
                    <li key={`${issue.code}-${issue.sheet}-${issue.cell}`}>
                      {issue.sheet ? `${issue.sheet}: ` : ''}
                      {issue.message}
                    </li>
                  ))}
                </ul>
              }
            />
          )}

          <Table<ValueRow>
            size="small"
            bordered
            rowKey="key"
            loading={loadingPreview}
            columns={columns}
            dataSource={rows}
            scroll={{ x: 1400 }}
            locale={{ emptyText: 'در این صفحه مقدار قابل نمایشی نیست.' }}
            pagination={{
              current: preview.pagination.page,
              pageSize: preview.pagination.page_size,
              total: preview.pagination.total_readings,
              showSizeChanger: true,
              pageSizeOptions: ['50', '100', '200', '500'],
              showTotal: (total) =>
                `${total} ردیف قرائت در کل فایل (صفحه‌بندی بر اساس ردیف قرائت)`,
              onChange: (nextPage, nextPageSize) => {
                setPage(nextPage);
                setPageSize(nextPageSize);
              },
            }}
          />
        </Card>
      )}
    </Space>
  );
}
