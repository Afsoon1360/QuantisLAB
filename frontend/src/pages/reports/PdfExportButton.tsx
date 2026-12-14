import { useCallback, useEffect, useState } from 'react';
import { Button, Space, Tag, message } from 'antd';
import { DownloadOutlined, FilePdfOutlined, ReloadOutlined } from '@ant-design/icons';

import {
  ApiError,
  createReportPdf,
  fetchReportPdfs,
  type PdfEntry,
} from '../../api/reports';

interface Props {
  reportId: number;
  /** Only a user with results.approve may render a PDF; everyone else may download. */
  canCreate: boolean;
}

/**
 * Official PDF of one report version (021). The server builds the Persian PDF from
 * the published revision and keeps its hash, so this button never re-creates a
 * report and never changes an existing PDF.
 */
export default function PdfExportButton({ reportId, canCreate }: Props) {
  const [pdf, setPdf] = useState<PdfEntry | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const payload = await fetchReportPdfs(reportId);
      setPdf(payload.items[0] ?? null);
    } catch {
      // The list is optional: a missing PDF is not an error on the report row.
      setPdf(null);
    } finally {
      setLoading(false);
    }
  }, [reportId]);

  useEffect(() => {
    void load();
  }, [load]);

  const create = async () => {
    setBusy(true);
    try {
      const created = await createReportPdf(reportId);
      setPdf(created);
      message.success('PDF فارسی ساخته شد.');
    } catch (caught) {
      message.error(caught instanceof ApiError ? caught.message : 'ساخت PDF انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  if (pdf) {
    return (
      <Space size={4} wrap>
        <Button
          size="small"
          type="link"
          icon={<DownloadOutlined />}
          href={pdf.download_url}
          title={`${pdf.page_count} صفحه — ${pdf.file_sha256.slice(0, 12)}`}
        >
          PDF
        </Button>
        <Tag color={pdf.is_official ? 'green' : 'orange'}>{pdf.label}</Tag>
      </Space>
    );
  }

  return (
    <Space size={4}>
      <Button
        size="small"
        icon={<FilePdfOutlined />}
        loading={busy || loading}
        disabled={!canCreate}
        title={canCreate ? 'ساخت PDF رسمی فارسی' : 'ساخت PDF به نقش مسئول فنی نیاز دارد'}
        onClick={() => void create()}
      >
        PDF
      </Button>
      <Button
        size="small"
        type="text"
        icon={<ReloadOutlined />}
        onClick={() => void load()}
        title="بررسی دوباره"
      />
    </Space>
  );
}
