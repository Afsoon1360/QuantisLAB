import { useCallback, useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Alert,
  Button,
  Card,
  Empty,
  Input,
  Pagination,
  Select,
  Space,
  Spin,
  Statistic,
  Typography,
  message,
} from 'antd';
import { ReloadOutlined } from '@ant-design/icons';

import {
  ApiError,
  approveResultVersion,
  bulkApprove,
  changeResultVersion,
  fetchRunResults,
  fetchRuns,
  type BulkApproveSkipped,
  type RunEntry,
  type RunResultRow,
  type RunResultsPayload,
} from '../../api/results';
import { useAuth } from '../../components/AuthContext';
import LatinText from '../../components/LatinText';
import { formatDateTime } from '../../utils/format';
import BulkApproveBar from './BulkApproveBar';
import ChangeValueModal, { type ChangeFormValues } from './ChangeValueModal';
import ResultsTable from './ResultsTable';
import RetestCyclePanel from './RetestCyclePanel';
import TraceDrawer from './TraceDrawer';

const { Text, Title } = Typography;

const PAGE_SIZE = 50;

/**
 * Expert review page (013). It reads the stored run results and sends every change to
 * the versioned API; it never computes a value or writes a scientific default.
 */
export default function RunReviewPage() {
  const { user } = useAuth();
  const canReview = (user?.capabilities ?? []).includes('results.approve');

  const [searchParams] = useSearchParams();
  const initialRun = Number(searchParams.get('run')) || null;
  const [runs, setRuns] = useState<RunEntry[]>([]);
  const [runsLoading, setRunsLoading] = useState(true);
  const [runId, setRunId] = useState<number | null>(initialRun);
  const [payload, setPayload] = useState<RunResultsPayload | null>(null);

  // The dashboard queue links here with the same filter it counted (014 FR-002).
  const [filter, setFilter] = useState<'all' | 'needs_review'>(
    searchParams.get('filter') === 'needs_review' ? 'needs_review' : 'all',
  );
  const [element, setElement] = useState('');
  const [sample, setSample] = useState('');
  const [page, setPage] = useState(1);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [traceRow, setTraceRow] = useState<RunResultRow | null>(null);
  const [changeRow, setChangeRow] = useState<RunResultRow | null>(null);
  const [changeError, setChangeError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [skipped, setSkipped] = useState<BulkApproveSkipped[]>([]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setRunsLoading(true);
      try {
        const data = await fetchRuns();
        if (!cancelled) {
          setRuns(data.runs);
          setRunId((current) => current ?? data.runs[0]?.id ?? null);
        }
      } catch (caught) {
        if (!cancelled) {
          setError(caught instanceof Error ? caught.message : 'دریافت نوبت‌ها انجام نشد.');
        }
      } finally {
        if (!cancelled) {
          setRunsLoading(false);
        }
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, []);

  const load = useCallback(async () => {
    if (runId === null) {
      setPayload(null);
      return;
    }
    setLoading(true);
    try {
      const data = await fetchRunResults(runId, {
        filter,
        page,
        pageSize: PAGE_SIZE,
        element: element.trim(),
        sample: sample.trim(),
      });
      setPayload(data);
      setSelectedIds([]);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت نتایج انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, [element, filter, page, runId, sample]);

  useEffect(() => {
    void load();
  }, [load]);

  const rows = payload?.results ?? [];
  const selectedRows = useMemo(
    () => rows.filter((row) => selectedIds.includes(row.id)),
    [rows, selectedIds],
  );

  const runOptions = runs.map((run) => ({
    value: run.id,
    label: `#${run.id} — ${formatDateTime(run.run_at)} — ${run.files} فایل`,
  }));

  const handleChangeSubmit = async (values: ChangeFormValues) => {
    if (!changeRow) {
      return;
    }
    setBusy(true);
    setChangeError(null);
    try {
      const response = await changeResultVersion(changeRow.id, {
        value: values.value,
        unit: values.unit,
        reason: values.reason,
        expected_version_no: changeRow.review.version_no,
      });
      message.success(`نسخهٔ ${response.version_no} ثبت شد و به تأیید تازه نیاز دارد.`);
      setChangeRow(null);
      await load();
    } catch (caught) {
      setChangeError(caught instanceof ApiError ? caught.message : 'ثبت تغییر انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const handleApprove = async (row: RunResultRow) => {
    if (!row.review.version_no) {
      return;
    }
    setBusy(true);
    try {
      await approveResultVersion(row.id, row.review.version_no);
      message.success('نتیجه تأیید شد.');
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'تأیید نتیجه انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const handleBulkApprove = async () => {
    if (selectedRows.length === 0) {
      return;
    }
    setBusy(true);
    setSkipped([]);
    try {
      const expected: Record<number, number | null> = {};
      for (const row of selectedRows) {
        expected[row.id] = row.review.version_no;
      }
      const result = await bulkApprove(
        selectedRows.map((row) => row.id),
        expected,
      );
      setSkipped(result.skipped);
      message.success(`${result.approved_count} ردیف تأیید شد؛ ${result.skipped_count} ردیف کنار گذاشته شد.`);
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'تأیید گروهی انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div dir="rtl">
      <Title level={4}>بازبینی نتایج نوبت</Title>
      <Text type="secondary">
        هر ردیف، وضعیت مستقل خود را دارد؛ تأیید یک عنصر به معنای تأیید عناصر دیگر نیست.
      </Text>

      <Card style={{ marginTop: 16 }}>
        <Space wrap size="middle">
          <Select
            style={{ minWidth: 320 }}
            placeholder="نوبت دستگاه"
            loading={runsLoading}
            value={runId ?? undefined}
            options={runOptions}
            onChange={(value) => {
              setRunId(value);
              setPage(1);
              setSelectedIds([]);
              setSkipped([]);
            }}
            notFoundContent={runsLoading ? 'در حال دریافت…' : 'نوبتی ثبت نشده است.'}
          />
          <Select
            style={{ width: 200 }}
            value={filter}
            options={[
              { value: 'all', label: 'همهٔ ردیف‌ها' },
              { value: 'needs_review', label: 'فقط نیازمند بررسی' },
            ]}
            onChange={(value) => {
              setFilter(value);
              setPage(1);
            }}
          />
          <Input
            allowClear
            style={{ width: 160 }}
            placeholder="عنصر (مثلاً Cu)"
            value={element}
            onChange={(event) => {
              setElement(event.target.value);
              setPage(1);
            }}
          />
          <Input
            allowClear
            style={{ width: 200 }}
            placeholder="جست‌وجوی شناسه نمونه"
            value={sample}
            onChange={(event) => {
              setSample(event.target.value);
              setPage(1);
            }}
          />
          <Button icon={<ReloadOutlined />} onClick={() => void load()} loading={loading}>
            به‌روزرسانی
          </Button>
        </Space>
      </Card>

      {error ? <Alert style={{ marginTop: 12 }} type="error" showIcon message={error} /> : null}

      {payload ? (
        <Space size="large" style={{ marginTop: 16 }}>
          <Statistic title="کل نتایج" value={payload.count} />
          <Statistic title="نیازمند بررسی" value={payload.open_count} />
          <Statistic title="نمایش‌داده‌شده" value={payload.filtered_count} />
          {runId !== null ? (
            <Text type="secondary">
              نوبت <LatinText>#{runId}</LatinText> — {payload.run.instrument_name} —{' '}
              {payload.run.test_type}
            </Text>
          ) : null}
        </Space>
      ) : null}

      <div style={{ marginTop: 16 }}>
        <BulkApproveBar
          count={selectedRows.length}
          busy={busy}
          onApprove={() => void handleBulkApprove()}
        />
      </div>

      {skipped.length > 0 ? (
        <Alert
          style={{ marginTop: 12 }}
          type="warning"
          showIcon
          message="ردیف‌های کنار گذاشته‌شده در تأیید گروهی"
          description={
            <ul style={{ margin: 0, paddingInlineStart: 20 }}>
              {skipped.map((item) => (
                <li key={`${item.id}-${item.code}`}>
                  ردیف #{item.id}: {item.detail}
                </li>
              ))}
            </ul>
          }
          closable
          onClose={() => setSkipped([])}
        />
      ) : null}

      <Card style={{ marginTop: 16 }} styles={{ body: { padding: 0 } }}>
        {loading && !payload ? (
          <div style={{ padding: 32, textAlign: 'center' }}>
            <Spin />
          </div>
        ) : rows.length === 0 ? (
          <Empty
            style={{ padding: 32 }}
            description={
              runId === null
                ? 'نوبتی انتخاب نشده است.'
                : 'برای این نوبت نتیجه‌ای ثبت نشده است؛ ابتدا فایل را با روش مصوب پردازش کنید.'
            }
          />
        ) : (
          <ResultsTable
            rows={rows}
            loading={loading}
            canReview={canReview}
            selectedIds={selectedIds}
            onSelect={setSelectedIds}
            onTrace={setTraceRow}
            onChange={(row) => {
              setChangeError(null);
              setChangeRow(row);
            }}
            onApprove={(row) => void handleApprove(row)}
          />
        )}
      </Card>

      {payload && payload.filtered_count > PAGE_SIZE ? (
        <Pagination
          style={{ marginTop: 16, textAlign: 'center' }}
          current={payload.pagination.page}
          pageSize={payload.pagination.page_size}
          total={payload.filtered_count}
          showSizeChanger={false}
          onChange={setPage}
        />
      ) : null}

      <RetestCyclePanel />

      <TraceDrawer row={traceRow} onClose={() => setTraceRow(null)} />
      <ChangeValueModal
        row={changeRow}
        busy={busy}
        error={changeError}
        onCancel={() => setChangeRow(null)}
        onSubmit={(values) => void handleChangeSubmit(values)}
      />
    </div>
  );
}
