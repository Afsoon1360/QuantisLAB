import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Alert, Button, Card, Space, Spin, Table, Tag, Typography, Upload } from 'antd';
import type { TableProps, UploadProps } from 'antd';
import { InboxOutlined, ReloadOutlined } from '@ant-design/icons';

import {
  ApiError,
  fetchFiles,
  uploadFile,
  type FileListEntry,
  type FileListPayload,
} from '../../api/imports';
import RawDataBadge, { RAW_DATA_NOTICE } from '../../components/RawDataBadge';
import { formatCount, formatDateTime } from '../../utils/format';

const { Dragger } = Upload;
const { Text, Title } = Typography;

const STATUS_COLORS: Record<string, string> = {
  FILE_UPLOADED: 'default',
  PARSED: 'blue',
  NEEDS_MAPPING: 'orange',
  READY_FOR_QC: 'green',
  PARSE_FAILED: 'red',
};

/** Filters the dashboard cards link to; the server decides each list (014 FR-002). */
const FILTER_LABELS: Record<string, string> = {
  parse_failed: 'فقط فایل‌های با خطای پارس',
  unmapped: 'فقط فایل‌های دارای کد بی‌تطبیق',
  no_method: 'فقط فایل‌های بدون روش مصوب',
};

const columns: TableProps<FileListEntry>['columns'] = [
  {
    title: 'شناسه',
    dataIndex: 'id',
    width: 80,
    render: (id: number) => <Text dir="ltr">{formatCount(id)}</Text>,
  },
  {
    title: 'نام فایل',
    dataIndex: 'original_filename',
    render: (name: string, row) => (
      <Space orientation="vertical" size={0}>
        <Link to={`/imports/${row.id}`}>{name}</Link>
        <Text type="secondary" dir="ltr" style={{ fontSize: 12 }}>
          {row.sha256.slice(0, 16)}…
        </Text>
      </Space>
    ),
  },
  {
    title: 'وضعیت',
    dataIndex: 'parse_status',
    width: 150,
    render: (status: string, row) => (
      <Tag color={STATUS_COLORS[status] ?? 'default'}>{row.parse_status_label}</Tag>
    ),
  },
  {
    title: 'شیت‌های غایب',
    width: 140,
    render: (_, row) => {
      const missing = row.sheets.filter((sheet) => sheet.status === 'missing').length;
      return missing === 0 ? (
        <Tag color="green">هیچ‌کدام</Tag>
      ) : (
        <Tag color="red">{formatCount(missing)} شیت</Tag>
      );
    },
  },
  {
    title: 'قرائت‌ها',
    dataIndex: 'reading_count',
    width: 100,
    render: (count: number) => <Text dir="ltr">{formatCount(count)}</Text>,
  },
  {
    title: 'مقادیر',
    dataIndex: 'value_count',
    width: 100,
    render: (count: number) => <Text dir="ltr">{formatCount(count)}</Text>,
  },
  {
    title: 'نکته‌های ساختاری',
    dataIndex: 'issue_count',
    width: 130,
    render: (count: number) => <Text dir="ltr">{formatCount(count)}</Text>,
  },
  {
    title: 'زمان بارگذاری',
    dataIndex: 'uploaded_at',
    width: 160,
    render: (value: string) => <Text>{formatDateTime(value)}</Text>,
  },
];

/**
 * File list with the upload area (003 US1). Uploading navigates straight to the newest
 * file's structural preview; the list itself carries no result, verdict or factor.
 */
export default function ImportFileList() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const filter = searchParams.get('filter') ?? '';
  const [payload, setPayload] = useState<FileListPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [duplicate, setDuplicate] = useState<{ file: File; existingId: number } | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setPayload(await fetchFiles(filter || undefined));
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت فهرست فایل‌ها انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => {
    void load();
  }, [load]);

  const send = useCallback(
    async (file: File, confirmDuplicate = false) => {
      setUploading(true);
      setError(null);
      setDuplicate(null);
      try {
        const result = await uploadFile(file, confirmDuplicate);
        navigate(`/imports/${result.id}`);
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
    [navigate],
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

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <RawDataBadge />

      <Card title="بارگذاری فایل خروجی دستگاه ICP-OES">
        <Dragger {...draggerProps}>
          <p className="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p className="ant-upload-text">فایل اکسل دستگاه را انتخاب یا اینجا رها کنید</p>
          <p className="ant-upload-hint">
            فقط فایل <Text dir="ltr">.xlsx</Text> پذیرفته می‌شود؛ نوع واقعی محتوا جدا از پسوند
            بررسی می‌شود. {RAW_DATA_NOTICE}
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
            title={error}
            onClose={() => setError(null)}
          />
        )}

        {duplicate && (
          <Alert
            style={{ marginTop: 16 }}
            type="warning"
            showIcon
            title="این فایل با همان اثرانگشت SHA-256 قبلاً ثبت شده است."
            description={
              <Space orientation="vertical">
                <Text>
                  برای جلوگیری از نتیجهٔ تکراری هیچ رکورد تازه‌ای ساخته نشد. اگر ثبت نسخهٔ تکراری
                  لازم است، صریحاً تأیید کنید.
                </Text>
                <Space>
                  {duplicate.existingId > 0 && (
                    <Button size="small" onClick={() => navigate(`/imports/${duplicate.existingId}`)}>
                      مشاهدهٔ فایل ثبت‌شده
                    </Button>
                  )}
                  <Button danger size="small" onClick={() => void send(duplicate.file, true)}>
                    ثبت به‌عنوان نسخهٔ تکراری
                  </Button>
                </Space>
              </Space>
            }
          />
        )}
      </Card>

      <Card
        title={
          <Space>
            <span>{filter ? FILTER_LABELS[filter] ?? 'فهرست فیلترشده' : 'فایل‌های بارگذاری‌شده'}</span>
            {filter ? (
              <Button
                size="small"
                onClick={() => setSearchParams({})}
              >
                حذف فیلتر
              </Button>
            ) : null}
          </Space>
        }
        extra={
          <Button icon={<ReloadOutlined />} onClick={() => void load()} loading={loading}>
            تازه‌سازی
          </Button>
        }
      >
        <Title level={5} style={{ marginTop: 0, fontWeight: 500 }}>
          هر ردیف فقط ساختار فایل را توصیف می‌کند؛ هیچ نتیجهٔ علمی یا ارزیابی QC در این فهرست نیست.
        </Title>
        <Table<FileListEntry>
          size="small"
          bordered
          rowKey="id"
          loading={loading}
          columns={columns}
          dataSource={payload?.files ?? []}
          scroll={{ x: 1100 }}
          locale={{ emptyText: 'هنوز هیچ فایلی بارگذاری نشده است.' }}
          pagination={
            (payload?.files.length ?? 0) > 20
              ? { pageSize: 20, showTotal: (total) => `${formatCount(total)} فایل` }
              : false
          }
        />
        {payload && payload.count >= payload.limit && (
          <Text type="secondary" style={{ display: 'block', marginTop: 8 }}>
            فقط {formatCount(payload.limit)} فایل آخر نمایش داده می‌شود.
          </Text>
        )}
      </Card>
    </Space>
  );
}
